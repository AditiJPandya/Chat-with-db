"""Milestone 5: question -> SQL -> validate -> run -> table, with one retry (D11).

The pipeline never raises for expected problems. It returns a PipelineResult with a
status and a message that is safe to show to the user.
"""
from dataclasses import dataclass, field
from decimal import Decimal

import pandas as pd
from sqlalchemy.exc import DBAPIError

from executor import run_query
from llm import LLMError, generate_sql
from prompts import (CANNOT_ANSWER, SYSTEM_PROMPT, build_prompt,
                     build_retry_prompt)
from validator import UnsafeSQLError, validate_sql

# status values
OK = "ok"
CANNOT = "cannot_answer"   # the question is off-topic for this database
UNSAFE = "unsafe"          # the validator rejected the SQL
DB_ERROR = "db_error"      # the database failed twice
LLM_ERROR = "llm_error"    # the AI service is down/busy


@dataclass
class PipelineResult:
    question: str
    status: str
    message: str = ""                 # friendly text for the user
    sql: str = ""                     # the SQL that was run (or rejected)
    data: pd.DataFrame = field(default_factory=pd.DataFrame)
    truncated: bool = False           # result was cut at the row cap
    retried: bool = False             # the one retry was used
    attempts: list[str] = field(default_factory=list)  # every SQL tried (for debugging)


def _to_dataframe(columns, rows) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=columns)
    for col in df.columns:  # NUMERIC columns arrive as Decimal; charts need floats
        if df[col].map(lambda v: isinstance(v, Decimal) or v is None).all() and len(df):
            df[col] = df[col].astype(float)
    return df


def _db_message(exc: DBAPIError) -> str:
    return str(exc.orig).strip().splitlines()[0] if exc.orig else "database error"


def answer(question: str, schema_text: str, engine, llm=generate_sql) -> PipelineResult:
    """Answer one question. `engine` must be the READ-ONLY engine; `llm` can be faked in tests."""
    result = PipelineResult(question=question, status=OK)

    prompt = build_prompt(schema_text, question)
    for attempt in (1, 2):  # attempt 2 only happens after a database error
        try:
            sql = llm(prompt, system=SYSTEM_PROMPT)
        except LLMError as exc:
            result.status, result.message = LLM_ERROR, str(exc)
            return result

        if sql.strip() == CANNOT_ANSWER:
            result.status = CANNOT
            result.message = ("I can only answer questions about the Olist e-commerce data "
                              "(orders, customers, products, sellers, payments, reviews).")
            return result

        result.attempts.append(sql)
        result.sql = sql
        try:
            safe_sql = validate_sql(sql)
        except UnsafeSQLError as exc:  # never retry a safety rejection
            result.status = UNSAFE
            result.message = f"I could not run that query safely: {exc}"
            return result

        try:
            query = run_query(engine, safe_sql)
        except DBAPIError as exc:
            error = _db_message(exc)
            if attempt == 1:  # D11: exactly one retry, with the error shown to the model
                result.retried = True
                prompt = build_retry_prompt(schema_text, question, safe_sql, error)
                continue
            result.status = DB_ERROR
            result.message = f"The database could not run the query, even after a retry: {error}"
            return result

        result.data = _to_dataframe(query.columns, query.rows)
        result.truncated = query.truncated
        result.sql = safe_sql
        if query.truncated:
            result.message = f"Showing the first {len(query.rows)} rows only."
        elif result.data.empty:
            result.message = "The query ran, but returned no rows."
        return result

    return result  # not reached
