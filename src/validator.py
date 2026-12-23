"""Safety layer 1 (decision D6): parse the LLM's SQL and accept it only if it is
exactly ONE read-only SELECT on allowed tables. We parse (sqlglot), we do not
search for words, so `updated_at` and 'drop' inside a string are not blocked.

This is NOT the only protection: the read-only DB user, the timeout and the row
limit still apply even if this validator has a bug (defence in depth).
"""
import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

ALLOWED_TABLES = {
    "customers", "geolocation", "order_items", "order_payments", "order_reviews",
    "orders", "product_category_name_translation", "products", "sellers",
}
SCHEMA_NAME = "olist"

# Statement types that can change data or the database. Searched in the WHOLE
# tree, because a SELECT can hide one: WITH x AS (DELETE ... RETURNING *) SELECT ...
FORBIDDEN_NODES = (
    exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
    exp.TruncateTable, exp.Command, exp.Copy, exp.Set, exp.Use, exp.Grant,
    exp.Transaction, exp.Pragma, exp.Execute,
    exp.Into,  # SELECT ... INTO creates a table
    exp.Lock,  # SELECT ... FOR UPDATE takes row locks
)

# Functions with side effects or that reach outside the database.
FORBIDDEN_FUNCTION_PREFIXES = ("pg_", "lo_", "dblink", "set_config", "current_setting")


class UnsafeSQLError(ValueError):
    """The SQL was rejected. The message says why (shown to the user / logs)."""


def validate_sql(sql: str, allowed_tables: set[str] = ALLOWED_TABLES) -> str:
    """Return the SQL (without trailing semicolons) if safe, else raise UnsafeSQLError."""
    if not sql or not sql.strip():
        raise UnsafeSQLError("Empty SQL.")

    try:
        statements = sqlglot.parse(sql, read="postgres")
    except SqlglotError as exc:
        raise UnsafeSQLError(f"Could not parse the SQL: {str(exc)[:100]}") from exc

    # A trailing comment can show up as a bare Semicolon node; ignore those.
    statements = [s for s in statements if s is not None and not isinstance(s, exp.Semicolon)]
    if len(statements) != 1:
        raise UnsafeSQLError(f"Exactly one statement is allowed, got {len(statements)}.")
    tree = statements[0]

    if not isinstance(tree, (exp.Select, exp.SetOperation, exp.Subquery)):
        raise UnsafeSQLError(f"Only SELECT queries are allowed, got {type(tree).__name__}.")

    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    # A CTE named like a system table could hide a real system-table read inside its
    # own definition (WITH pg_shadow AS (SELECT * FROM pg_shadow) ...). All system
    # catalog tables start with "pg_", so refuse such names.
    for name in cte_names:
        if name.startswith("pg_"):
            raise UnsafeSQLError(f"CTE name '{name}' is not allowed.")

    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeSQLError(f"Forbidden operation: {type(node).__name__}.")

        if isinstance(node, exp.Table):
            name = node.name.lower()
            schema = node.db.lower() if node.db else ""
            if node.catalog or (schema and schema != SCHEMA_NAME):
                raise UnsafeSQLError(f"Table '{node.sql()}' is outside the allowed schema.")
            if name not in allowed_tables and name not in cte_names:
                raise UnsafeSQLError(f"Table '{name}' is not allowed.")

        if isinstance(node, (exp.Anonymous, exp.Func)):
            fname = (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).lower()
            if fname.startswith(FORBIDDEN_FUNCTION_PREFIXES):
                raise UnsafeSQLError(f"Function '{fname}' is not allowed.")

    return tree.sql(dialect="postgres")  # normalised, single statement, no trailing ';'
