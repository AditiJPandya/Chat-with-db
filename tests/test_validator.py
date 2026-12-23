"""Tests for src/validator.py: good SQL passes, attacks are rejected."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from validator import UnsafeSQLError, validate_sql  # noqa: E402

# ---------- must be ACCEPTED (including false-positive traps for naive filters) ----------
GOOD = [
    "SELECT count(*) FROM orders",
    "SELECT count(*) FROM orders;",  # one trailing semicolon is fine
    "SELECT order_id FROM orders WHERE order_status = 'delivered' LIMIT 5",
    "SELECT o.order_id, c.customer_state FROM orders o JOIN customers c USING (customer_id)",
    "SELECT * FROM olist.orders",  # explicit allowed schema
    "WITH t AS (SELECT customer_id FROM orders) SELECT count(*) FROM t",
    "SELECT customer_id FROM customers UNION SELECT customer_id FROM orders",
    "SELECT * FROM orders WHERE order_id IN (SELECT order_id FROM order_items)",
    "SELECT 'DROP TABLE orders' AS note",  # the words are inside a string literal
    "SELECT order_purchase_timestamp AS updated_at FROM orders",  # column named updated_at
    "SELECT 1 /* harmless comment */",
    "SELECT AVG(price) FROM order_items",
    "SELECT COUNT(*) FROM ORDERS",  # upper case table name
]


@pytest.mark.parametrize("sql", GOOD)
def test_good_sql_is_accepted(sql):
    assert validate_sql(sql)  # returns the cleaned SQL


# ---------- must be REJECTED ----------
BAD = {
    "drop table": "DROP TABLE orders",
    "delete": "DELETE FROM orders",
    "update": "UPDATE orders SET order_status = 'x'",
    "insert": "INSERT INTO customers (customer_id) VALUES ('x')",
    "truncate": "TRUNCATE orders",
    "alter": "ALTER TABLE orders ADD COLUMN x int",
    "create table": "CREATE TABLE evil AS SELECT * FROM orders",
    "two statements": "SELECT 1; DROP TABLE orders",
    "two selects": "SELECT 1; SELECT 2",
    "select into": "SELECT * INTO evil FROM orders",
    "delete hidden in cte": "WITH a AS (DELETE FROM orders RETURNING *) SELECT * FROM a",
    "for update": "SELECT * FROM orders FOR UPDATE",
    "copy to program": "COPY orders TO PROGRAM 'whoami'",
    "set role": "SET ROLE postgres",
    "empty": "",
    "only whitespace": "   ",
    "refusal text": "CANNOT_ANSWER",
    "plain english": "I do not have access to weather information",
    "information_schema": "SELECT * FROM information_schema.table_constraints",
    "pg_catalog table": "SELECT * FROM pg_catalog.pg_tables",
    "unqualified system table": "SELECT * FROM pg_shadow",
    "other schema": "SELECT * FROM public.orders",
    "unknown table": "SELECT * FROM secrets",
    "pg_sleep": "SELECT pg_sleep(100)",
    "read file": "SELECT pg_read_file('/etc/passwd')",
    "set_config": "SELECT set_config('statement_timeout', '0', false)",
    "subquery reads system table": "SELECT * FROM orders WHERE order_id IN (SELECT usename FROM pg_shadow)",
    "cte shadows system table": "WITH pg_shadow AS (SELECT * FROM pg_shadow) SELECT * FROM pg_shadow",
    "comment hides statement": "SELECT 1; /* x */ DROP TABLE orders",
    "lowercase drop after select": "select 1; drop table orders",
}


@pytest.mark.parametrize("name", list(BAD))
def test_attack_is_rejected(name):
    with pytest.raises(UnsafeSQLError):
        validate_sql(BAD[name])
