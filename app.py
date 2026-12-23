"""Milestone 6a: Streamlit front end. Run with:  streamlit run app.py

A thin screen on top of pipeline.answer(). All the real logic lives in src/.
"""
import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
load_dotenv(Path(__file__).resolve().parent / ".env")

from charts import choose_chart  # noqa: E402
from pipeline import CANNOT, DB_ERROR, LLM_ERROR, OK, UNSAFE, answer  # noqa: E402
from schema import get_engine, get_schema_text  # noqa: E402

st.set_page_config(page_title="Chat with your database", page_icon=":speech_balloon:", layout="wide")


@st.cache_resource  # runs ONCE, then reused on every rerun (Streamlit reruns the script on each click)
def load_resources():
    # The app only ever uses the READ-ONLY database user.
    engine = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])
    return engine, get_schema_text(engine)


st.title("Chat with your database")
st.caption(
    "Ask a question about the Olist e-commerce data in plain English. "
    "The AI sees only the table structure, never your data."
)

try:
    engine, schema_text = load_resources()
except Exception as exc:  # noqa: BLE001 (show a friendly message, not a stack trace)
    st.error("Could not connect to the database. Is PostgreSQL running?")
    st.caption(f"Details: {type(exc).__name__}")
    st.stop()

EXAMPLES = [
    "How many orders are there?",
    "Which 5 states have the most customers? Give the state and the number of customers.",
    "What are the top 5 product categories by revenue, in English?",
    "How many orders were placed in each month of 2017?",
    "What is the average review score?",
]


def pick_example(text: str):  # button callback: runs BEFORE the script reruns
    st.session_state["pending"] = text


with st.form("ask"):  # a form lets Enter submit and avoids a rerun on every keystroke
    question = st.text_input(
        "Your question",
        placeholder="e.g. Which 5 states have the most customers? Give the state and the number of customers.",
    )
    submitted = st.form_submit_button("Ask")

st.caption("Or try an example:")
for example in EXAMPLES:
    st.button(example, on_click=pick_example, args=(example,), key=f"ex_{example}")

pending = st.session_state.pop("pending", None)
to_ask = pending or (question.strip() if submitted else "")
if to_ask:
    with st.spinner("Thinking..."):
        # session_state survives reruns, so the answer stays on screen
        st.session_state["result"] = answer(to_ask, schema_text, engine)

result = st.session_state.get("result")
if result is not None:
    st.subheader(result.question)

    if result.status == OK:
        if result.data.empty:
            st.info(result.message)
        else:
            choice = choose_chart(result.data)  # None means: table only (rule in src/charts.py)
            if choice is not None and choice.kind == "line":
                st.line_chart(result.data, x=choice.x, y=choice.y)
            elif choice is not None:
                st.bar_chart(result.data, x=choice.x, y=choice.y, sort=False)  # keep the SQL's order
            st.dataframe(result.data, width="stretch", hide_index=True)
            st.caption(f"{len(result.data)} row(s)")
            if result.truncated:
                st.warning(result.message)
    elif result.status == CANNOT:
        st.info(result.message)
    elif result.status == UNSAFE:
        st.warning(result.message)
    elif result.status == LLM_ERROR:
        st.warning(result.message)
    elif result.status == DB_ERROR:
        st.error(result.message)

    if result.sql:
        with st.expander("Show the SQL that was run" + (" (after 1 retry)" if result.retried else "")):
            st.code(result.sql, language="sql")
