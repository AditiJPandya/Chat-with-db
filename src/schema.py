"""Milestone 2: read the database structure and turn it into text for the LLM.

Only METADATA is read here (table/column names, types, keys). No row data is
ever fetched, which is the privacy promise of this project (decision D3).
"""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL

load_dotenv()

SCHEMA_NAME = "olist"


def get_engine(user: str, password: str):
    """Build an engine for the olist database. Reads host/port/db from .env."""
    url = URL.create(  # URL.create escapes special characters in the password
        "postgresql+psycopg2",
        username=user,
        password=password,
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=os.environ["DB_NAME"],
    )
    # search_path lets queries say `orders` instead of `olist.orders`
    return create_engine(url, connect_args={"options": f"-csearch_path={SCHEMA_NAME}"})


def get_schema_text(engine, schema: str = SCHEMA_NAME) -> str:
    """Return the schema as compact text: one block per table, one line per column."""
    insp = inspect(engine)
    blocks = []
    for table in sorted(insp.get_table_names(schema=schema)):
        pk_list = insp.get_pk_constraint(table, schema=schema)["constrained_columns"]
        pk_cols = set(pk_list) if len(pk_list) == 1 else set()  # single-column PK only

        # map each FK column to "other_table.other_column"
        fk_map = {}
        for fk in insp.get_foreign_keys(table, schema=schema):
            for col, ref_col in zip(fk["constrained_columns"], fk["referred_columns"]):
                fk_map[col] = f"{fk['referred_table']}.{ref_col}"

        lines = [f"TABLE {table}"]
        for col in insp.get_columns(table, schema=schema):
            parts = [f"  {col['name']} {col['type']}"]
            if col["name"] in pk_cols:
                parts.append("PRIMARY KEY")
            if col["name"] in fk_map:
                parts.append(f"-> {fk_map[col['name']]}")
            lines.append(" ".join(parts))
        if len(pk_list) > 1:  # composite key: show the pair once, not per column
            lines.append(f"  PRIMARY KEY ({', '.join(pk_list)})")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


if __name__ == "__main__":
    engine = get_engine(os.environ["DB_ADMIN_USER"], os.environ["DB_ADMIN_PASSWORD"])
    text = get_schema_text(engine)
    print(text)
    print(f"\n[{len(text)} characters, about {len(text) // 4} tokens]")
