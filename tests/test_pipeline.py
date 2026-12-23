"""Pipeline tests with a FAKE llm (no Gemini calls) against the real database."""
import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
load_dotenv(ROOT / ".env")

import pipeline  # noqa: E402
from llm import LLMError  # noqa: E402
from schema import get_engine, get_schema_text  # noqa: E402

pytestmark = pytest.mark.skipif(
    "DB_READONLY_PASSWORD" not in os.environ, reason="read-only DB user not configured"
)


@pytest.fixture(scope="module")
def engine():
    eng = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])
    yield eng
    eng.dispose()


@pytest.fixture(scope="module")
def schema_text(engine):
    return get_schema_text(engine)


class FakeLLM:
    """Returns scripted answers one by one and remembers the prompts it received."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []

    def __call__(self, prompt, system=None):
        self.prompts.append(prompt)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_happy_path(engine, schema_text):
    llm = FakeLLM("SELECT count(*) AS n FROM orders")
    r = pipeline.answer("How many orders?", schema_text, engine, llm=llm)
    assert r.status == pipeline.OK and not r.retried
    assert r.data["n"].iloc[0] == 99441


def test_numeric_decimal_becomes_float(engine, schema_text):
    llm = FakeLLM("SELECT sum(price) AS total FROM order_items")
    r = pipeline.answer("Total price?", schema_text, engine, llm=llm)
    assert r.data["total"].dtype == "float64"


def test_cannot_answer_does_not_touch_database(engine, schema_text):
    r = pipeline.answer("What is the weather?", schema_text, engine, llm=FakeLLM("CANNOT_ANSWER"))
    assert r.status == pipeline.CANNOT and r.data.empty and r.sql == ""


def test_unsafe_sql_is_rejected_and_not_retried(engine, schema_text):
    llm = FakeLLM("DROP TABLE orders", "SELECT 1")  # second answer must never be used
    r = pipeline.answer("Delete everything", schema_text, engine, llm=llm)
    assert r.status == pipeline.UNSAFE and not r.retried
    assert len(llm.prompts) == 1


def test_db_error_then_successful_retry(engine, schema_text):
    llm = FakeLLM("SELECT no_such_column FROM orders", "SELECT count(*) AS n FROM orders")
    r = pipeline.answer("How many orders?", schema_text, engine, llm=llm)
    assert r.status == pipeline.OK and r.retried
    assert len(r.attempts) == 2
    # the retry prompt must show the model its failed SQL and the database error
    assert "no_such_column" in llm.prompts[1] and "does not exist" in llm.prompts[1]


def test_db_error_twice_gives_friendly_failure(engine, schema_text):
    llm = FakeLLM("SELECT bad1 FROM orders", "SELECT bad2 FROM orders", "SELECT 1")
    r = pipeline.answer("Q", schema_text, engine, llm=llm)
    assert r.status == pipeline.DB_ERROR and r.retried
    assert len(llm.prompts) == 2  # exactly ONE retry, never a third call


def test_retry_answer_is_also_validated(engine, schema_text):
    llm = FakeLLM("SELECT bad FROM orders", "DROP TABLE orders")
    r = pipeline.answer("Q", schema_text, engine, llm=llm)
    assert r.status == pipeline.UNSAFE


def test_llm_outage_is_reported_not_raised(engine, schema_text):
    llm = FakeLLM(LLMError("The AI service is busy right now. Please try again in a minute."))
    r = pipeline.answer("Q", schema_text, engine, llm=llm)
    assert r.status == pipeline.LLM_ERROR and "busy" in r.message


def test_empty_result_has_message(engine, schema_text):
    llm = FakeLLM("SELECT * FROM orders WHERE order_status = 'no-such-status'")
    r = pipeline.answer("Q", schema_text, engine, llm=llm)
    assert r.status == pipeline.OK and r.data.empty and "no rows" in r.message


def test_row_cap_sets_truncated_flag(engine, schema_text):
    llm = FakeLLM("SELECT * FROM geolocation")
    r = pipeline.answer("Everything", schema_text, engine, llm=llm)
    assert r.truncated and len(r.data) == 1000 and "first 1000" in r.message
