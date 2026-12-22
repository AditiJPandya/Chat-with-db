"""Builds the text we send to the LLM. Tuned by hand in Milestone 3b."""

SYSTEM_PROMPT = """You are an expert PostgreSQL analyst.
Convert the user's question into ONE PostgreSQL SELECT query.

Rules:
- Use only the tables and columns listed in the schema. Never invent names.
- Return exactly one SELECT statement (a WITH ... SELECT is allowed).
- Return only the SQL. No explanation, no comments, no markdown.
- Do not modify data: no INSERT, UPDATE, DELETE, DROP, ALTER or CREATE.
- Use the join columns shown by the arrows (->) in the schema.
"""


def build_prompt(schema_text: str, question: str) -> str:
    """The user message: the schema followed by the question."""
    return f"Database schema:\n\n{schema_text}\n\nQuestion: {question}\n\nSQL:"
