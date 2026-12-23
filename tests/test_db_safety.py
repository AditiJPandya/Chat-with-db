"""Tests that PostgreSQL itself enforces the safety layers (needs the olist database).

These deliberately SKIP the validator: they prove the database and executor protect
us even if the validator were bypassed or had a bug.
"""
import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy.exc import DBAPIError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
load_dotenv(ROOT / ".env")

from executor import run_query  # noqa: E402
from schema import get_engine  # noqa: E402

pytestmark = pytest.mark.skipif(
    "DB_READONLY_PASSWORD" not in os.environ, reason="read-only DB user not configured"
)


@pytest.fixture(scope="module")
def engine():
    eng = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])
    yield eng
    eng.dispose()


def test_select_works(engine):
    result = run_query(engine, "SELECT count(*) FROM orders")
    assert result.rows == [(99441,)] and not result.truncated


@pytest.mark.parametrize("sql", [
    "INSERT INTO customers (customer_id, customer_unique_id) VALUES ('x', 'y')",
    "UPDATE orders SET order_status = 'hacked'",
    "DELETE FROM orders",
    "DROP TABLE orders",
    "TRUNCATE orders",
    "CREATE TABLE evil (x int)",
])
def test_database_refuses_writes(engine, sql):
    # Send the statement straight to PostgreSQL as the read-only user, bypassing our
    # validator AND executor. Match the REASON, so a broken connection or a typo
    # cannot make this pass by accident.
    with engine.connect() as conn:
        with pytest.raises(DBAPIError, match="read-only transaction|permission denied|must be owner"):
            conn.exec_driver_sql(sql)


def test_executor_also_rejects_non_select(engine):
    # extra layer: the executor streams via a cursor, which only accepts SELECT
    with pytest.raises(DBAPIError):
        run_query(engine, "DELETE FROM orders")


def test_data_unchanged_after_attacks(engine):
    assert run_query(engine, "SELECT count(*) FROM orders").rows == [(99441,)]


def test_timeout_kills_slow_query(engine):
    with pytest.raises(DBAPIError, match="statement timeout"):
        run_query(engine, "SELECT pg_sleep(10)", timeout_ms=500)


def test_row_cap_truncates(engine):
    result = run_query(engine, "SELECT * FROM geolocation", max_rows=5)
    assert len(result.rows) == 5 and result.truncated


def test_small_result_not_truncated(engine):
    result = run_query(engine, "SELECT * FROM sellers LIMIT 3", max_rows=5)
    assert len(result.rows) == 3 and not result.truncated




def test_role_has_no_write_privilege_even_if_readonly_flag_is_turned_off(engine):
    # The read-only flag is a session setting; the role can switch it off. The real
    # protection is that the role has only SELECT privileges, so PostgreSQL still refuses.
    with engine.connect() as conn:
        conn.exec_driver_sql("SET default_transaction_read_only = off")
        conn.exec_driver_sql("SET TRANSACTION READ WRITE")
        with pytest.raises(DBAPIError, match="permission denied"):
            conn.exec_driver_sql("DELETE FROM orders")
