"""Milestone 3b helper (throwaway): run test questions through the prompt and
compare the RESULT of the LLM's SQL with a hand-written gold SQL (execution match).
The real validator/executor come in M4/M5; here the session is read-only + timeout.
"""
import os
import sys
import time
from decimal import Decimal

from sqlalchemy import text

from llm import generate_sql
from prompts import CANNOT_ANSWER, SYSTEM_PROMPT, build_prompt
from schema import get_engine, get_schema_text

QUESTIONS = [
    ("How many orders are there?",
     "SELECT COUNT(*) FROM orders"),
    ("How many delivered orders are there?",
     "SELECT COUNT(*) FROM orders WHERE order_status = 'delivered'"),
    ("Which 5 states have the most customers? Give the state and the number of customers.",
     "SELECT customer_state, COUNT(DISTINCT customer_unique_id) FROM customers GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 5"),
    ("What are the top 5 product categories by revenue, in English?",
     "SELECT t.product_category_name_english, SUM(oi.price) FROM order_items oi "
     "JOIN products p USING (product_id) "
     "JOIN product_category_name_translation t USING (product_category_name) "
     "GROUP BY 1 ORDER BY 2 DESC LIMIT 5"),
    ("What is the average review score?",
     "SELECT AVG(review_score) FROM order_reviews"),
    ("How many delivered orders arrived later than the estimated delivery date?",
     "SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' "
     "AND order_delivered_customer_date > order_estimated_delivery_date"),
    ("How many orders were placed in each month of 2017? Give the month number (1-12) and the order count.",
     "SELECT EXTRACT(MONTH FROM order_purchase_timestamp), COUNT(*) FROM orders "
     "WHERE EXTRACT(YEAR FROM order_purchase_timestamp) = 2017 GROUP BY 1"),
    ("Which seller sold the most items? Give the seller id and the number of items.",
     "SELECT seller_id, COUNT(*) FROM order_items GROUP BY 1 ORDER BY 2 DESC LIMIT 1"),
    ("What is the average delivery time in days for delivered orders?",
     "SELECT AVG(EXTRACT(EPOCH FROM (order_delivered_customer_date - order_purchase_timestamp)) / 86400) "
     "FROM orders WHERE order_status = 'delivered'"),
    ("What is the most common payment type? Give the type and the number of payments.",
     "SELECT payment_type, COUNT(*) FROM order_payments GROUP BY 1 ORDER BY 2 DESC LIMIT 1"),
    # --- harder questions with traps ---
    ("How many customers placed more than one order?",  # trap: customer_id is per order
     "SELECT COUNT(*) FROM (SELECT c.customer_unique_id FROM customers c "
     "JOIN orders o USING (customer_id) GROUP BY 1 HAVING COUNT(*) > 1) s"),
    ("How many orders have the status Canceled?",  # trap: data is lowercase 'canceled'
     "SELECT COUNT(*) FROM orders WHERE order_status = 'canceled'"),
    ("What percentage of orders were canceled?",
     "SELECT 100.0 * COUNT(*) FILTER (WHERE order_status = 'canceled') / COUNT(*) FROM orders"),
    ("What is the total price plus freight of all items in delivered orders?",
     "SELECT SUM(oi.price + oi.freight_value) FROM order_items oi "
     "JOIN orders o USING (order_id) WHERE o.order_status = 'delivered'"),
    ("Which payment type has the highest average payment value? Give the type and the average.",
     "SELECT payment_type, AVG(payment_value) FROM order_payments GROUP BY 1 ORDER BY 2 DESC LIMIT 1"),
    ("What are the top 3 cities by number of sellers?",
     "SELECT seller_city, COUNT(*) FROM sellers GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 3"),
    ("What is the weather today?", None),  # off-topic: expect a refusal, not SQL
]


def norm(value):
    if isinstance(value, (Decimal, float)):
        return round(float(value), 1)
    return value


def run(engine, sql):
    with engine.connect() as conn:
        conn.execute(text("SET statement_timeout = 10000"))
        conn.execute(text("SET default_transaction_read_only = on"))
        rows = conn.execute(text(sql)).fetchall()
        conn.rollback()
    return sorted(tuple(norm(v) for v in row) for row in rows)


def ask_llm(prompt):
    for attempt in range(3):  # retry transient API errors (503/504)
        try:
            return generate_sql(prompt, system=SYSTEM_PROMPT)
        except Exception as exc:  # noqa: BLE001 (throwaway script)
            print(f"   [API error, retry {attempt + 1}/3: {str(exc)[:60]}]")
            time.sleep(5 * (attempt + 1))
    return "API_FAILED"


def main():
    engine = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])
    schema_text = get_schema_text(engine)
    passed = 0
    scored = 0
    for i, (question, gold) in enumerate(QUESTIONS, 1):
        sql = ask_llm(build_prompt(schema_text, question))
        print(f"\n[{i}] {question}\n{sql}")
        scored += 1
        if gold is None:  # off-topic: the only correct output is CANNOT_ANSWER
            ok = sql.strip() == CANNOT_ANSWER
            print("   ->", "PASS" if ok else "FAIL (expected CANNOT_ANSWER)")
            passed += ok
            continue
        try:
            got, want = run(engine, sql), run(engine, gold)
            ok = got == want
            print("   ->", "PASS" if ok else f"FAIL\n      got : {got[:3]}\n      want: {want[:3]}")
            passed += ok
        except Exception as exc:  # noqa: BLE001
            print("   -> ERROR:", str(exc).splitlines()[0][:120])
        time.sleep(1)  # be gentle with the free-tier rate limit
    print(f"\nSCORE: {passed}/{scored}")


if __name__ == "__main__":
    sys.exit(main())


