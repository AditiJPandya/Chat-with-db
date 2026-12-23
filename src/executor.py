"""Safety layers 3 and 4 (D6): every query runs with a timeout and a row cap.

Layer 2 (the read-only DB user) comes from the engine passed in: build it with
get_engine(DB_READONLY_USER, DB_READONLY_PASSWORD), never with the admin user.
"""
from dataclasses import dataclass

from sqlalchemy import text

MAX_ROWS = 1000
TIMEOUT_MS = 10_000


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[tuple]
    truncated: bool  # True if more than max_rows rows existed and we stopped early


def run_query(engine, sql: str, max_rows: int = MAX_ROWS, timeout_ms: int = TIMEOUT_MS) -> QueryResult:
    """Run one already-validated SELECT. Raises sqlalchemy errors on DB failure/timeout."""
    with engine.connect() as conn:
        conn.execute(text(f"SET LOCAL statement_timeout = {int(timeout_ms)}"))
        conn.execute(text("SET TRANSACTION READ ONLY"))  # extra guard, even if the role changes
        # exec_driver_sql: send the SQL as-is (text() would treat ':name' as a parameter).
        # stream_results: fetch from the server in chunks, so a huge result is never
        # fully loaded into memory (only on this statement, not on the SET commands).
        result = conn.exec_driver_sql(sql, execution_options={"stream_results": True})
        columns = list(result.keys())
        rows = result.fetchmany(max_rows + 1)  # one extra row tells us if we cut the result
        truncated = len(rows) > max_rows
        result.close()
        conn.rollback()
    return QueryResult(columns, [tuple(r) for r in rows[:max_rows]], truncated)
