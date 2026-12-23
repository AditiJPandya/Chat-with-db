"""Tests for the evaluation's comparison rules (D14). If these are wrong, the accuracy is wrong."""
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "src"))

from run_eval import normalize_rows, results_match, summarize  # noqa: E402


def test_row_order_is_ignored():
    assert results_match([("a", 1), ("b", 2)], [("b", 2), ("a", 1)])


def test_int_float_decimal_are_equal():
    assert results_match([(2017, Decimal("49785.92"))], [(2017.0, 49785.92)])


def test_rounding_to_two_decimals():
    assert results_match([(4.155716,)], [(Decimal("4.1557165243"),)])
    assert not results_match([(4.16,)], [(4.15,)])  # a real difference still fails


def test_column_names_are_irrelevant_but_column_count_matters():
    assert results_match([("SP", 5)], [("SP", 5)])
    assert not results_match([("SP",)], [("SP", 5)])  # missing the count column


def test_column_order_matters():
    assert not results_match([(5, "SP")], [("SP", 5)])


def test_different_row_counts_fail():
    assert not results_match([(1,)], [(1,), (1,)])  # multiset, not set: duplicates count


def test_null_equals_null_and_nan():
    assert results_match([(None,)], [(float("nan"),)])


def test_booleans_are_not_turned_into_numbers():
    assert not results_match([(True,)], [(1,)])


def test_empty_results_match_each_other():
    assert results_match([], [])


def test_summary_excludes_llm_outages_from_the_score():
    rows = [
        {"label": "pass", "difficulty": "easy", "notes": False},
        {"label": "wrong_result", "difficulty": "hard", "notes": True},
        {"label": "llm_error", "difficulty": "easy", "notes": False},
    ]
    s = summarize(rows)
    assert s["overall"] == (1, 2) and s["llm_error"] == 1 and s["easy"] == (1, 1)
    assert s["with_notes"] == (0, 1) and s["without_notes"] == (1, 1)
