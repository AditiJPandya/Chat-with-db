"""Builds the text we send to the LLM. Tuned by hand in Milestone 3b."""

CANNOT_ANSWER = "CANNOT_ANSWER"

SYSTEM_PROMPT = f"""You are an expert PostgreSQL analyst.
Convert the user's question into ONE PostgreSQL SELECT query.

Rules:
- Use only the tables and columns listed in the schema. Never invent names.
  Never query system tables such as information_schema or pg_catalog.
- Return exactly one SELECT statement (a WITH ... SELECT is allowed).
- Return only the SQL. No explanation, no comments, no markdown.
- Do not modify data: no INSERT, UPDATE, DELETE, DROP, ALTER or CREATE.
- Use the join columns shown by the arrows (->) in the schema.
- If the question asks "which X has the most/highest ...", also return the value
  used for ranking (for example the count) as a second column.
- For "what percentage of ALL X", compute the denominator over all X with its own
  subquery (for example (SELECT COUNT(*) FROM orders)). Never let a JOIN to another
  table shrink the denominator.
- For "first", "second" or "nth" event per person, rank rows with
  ROW_NUMBER() OVER (PARTITION BY person ORDER BY time, id) in a CTE, then compare
  the ranked rows. Do not average gaps between all pairs of events.
- If the question is vague but about this data, do NOT refuse: pick the most
  reasonable interpretation and write the query. For example "best sellers" = most
  items sold, "are customers happy" = average review score, "how is the business
  doing" = number of orders and total revenue, "tell me about orders" = orders per
  status.
- Return exactly {CANNOT_ANSWER} and nothing else ONLY when the question has nothing
  to do with this data (for example weather, general knowledge) or asks about the
  database itself (its tables, keys or system catalogs) or asks to change data.
"""

# Facts about the Olist data that the schema alone cannot show.
DOMAIN_NOTES = """Notes about this data:
- customers.customer_id is created per ORDER, so it never repeats. A real person is
  identified by customers.customer_unique_id. For repeat customers, count distinct
  customer_unique_id.
- "Number of customers" means COUNT(DISTINCT customers.customer_unique_id), i.e. real
  people, not rows of the customers table.
- orders.order_status is lowercase. Allowed values: delivered, shipped, canceled,
  unavailable, invoiced, processing, created, approved. Always use the exact
  lowercase value, even if the question capitalizes it.
- Revenue means order_items.price. Freight is separate (order_items.freight_value).
- Product category names in products are Portuguese. For English names, join
  products.product_category_name = product_category_name_translation.product_category_name.
"""


def build_prompt(schema_text: str, question: str) -> str:
    """The user message: schema, domain notes, then the question."""
    return f"Database schema:\n\n{schema_text}\n\n{DOMAIN_NOTES}\nQuestion: {question}\n\nSQL:"


def build_retry_prompt(schema_text: str, question: str, failed_sql: str, error: str) -> str:
    """Second attempt after a database error (D11): show the model its own mistake."""
    return (
        f"Database schema:\n\n{schema_text}\n\n{DOMAIN_NOTES}\nQuestion: {question}\n\n"
        f"Your previous SQL failed.\nSQL:\n{failed_sql}\nDatabase error:\n{error}\n\n"
        "Write a corrected SQL query that follows all the rules.\n\nSQL:"
    )
