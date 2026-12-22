"""Milestone 3 helper: type a question, see the SQL the LLM writes. Does NOT run it."""
import os

from llm import generate_sql
from prompts import SYSTEM_PROMPT, build_prompt
from schema import get_engine, get_schema_text

engine = get_engine(os.environ["DB_ADMIN_USER"], os.environ["DB_ADMIN_PASSWORD"])
schema_text = get_schema_text(engine)  # read once; metadata only

print("Ask a question about the Olist data (empty line to quit).")
while True:
    question = input("\n> ").strip()
    if not question:
        break
    sql = generate_sql(build_prompt(schema_text, question), system=SYSTEM_PROMPT)
    print(sql)
