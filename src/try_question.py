"""Terminal front end for the pipeline: type a question, see SQL and results."""
import os

import pandas as pd

from pipeline import answer
from schema import get_engine, get_schema_text

# The app only ever uses the READ-ONLY database user (never the admin).
engine = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])
schema_text = get_schema_text(engine)  # read once; metadata only
pd.set_option("display.width", 140)

print("Ask a question about the Olist data (empty line to quit).")
while True:
    question = input("\n> ").strip()
    if not question:
        break
    r = answer(question, schema_text, engine)
    if r.sql:
        print(f"\nSQL{' (after 1 retry)' if r.retried else ''}:\n{r.sql}\n")
    if r.status == "ok":
        print(r.data.head(20).to_string(index=False))
    if r.message:
        print(f"[{r.status}] {r.message}")
