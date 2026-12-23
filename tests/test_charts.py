"""Tests for the chart-selection rule (src/charts.py)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from charts import choose_chart  # noqa: E402


def test_text_plus_number_is_bar():
    df = pd.DataFrame({"state": ["SP", "RJ", "MG"], "customers": [40302, 12384, 11259]})
    choice = choose_chart(df)
    assert (choice.kind, choice.x, choice.y) == ("bar", "state", "customers")


def test_number_first_text_second_is_still_charted():
    df = pd.DataFrame({"customers": [3, 2], "state": ["SP", "RJ"]})
    choice = choose_chart(df)
    assert (choice.kind, choice.x, choice.y) == ("bar", "state", "customers")


def test_datetime_column_is_line():
    df = pd.DataFrame({"day": pd.to_datetime(["2017-01-01", "2017-01-02"]), "orders": [5, 7]})
    assert choose_chart(df).kind == "line"


def test_year_month_text_is_line():
    df = pd.DataFrame({"month": ["2017-01", "2017-02", "2017-03"], "orders": [800, 1780, 2682]})
    assert choose_chart(df).kind == "line"


def test_single_row_is_not_charted():
    assert choose_chart(pd.DataFrame({"state": ["SP"], "n": [1]})) is None


def test_more_than_50_rows_is_not_charted():
    df = pd.DataFrame({"k": [f"c{i}" for i in range(51)], "v": range(51)})
    assert choose_chart(df) is None
    assert choose_chart(df.head(50)) is not None  # exactly 50 is allowed


def test_three_columns_not_charted():
    assert choose_chart(pd.DataFrame({"a": ["x", "y"], "b": [1, 2], "c": [3, 4]})) is None


def test_one_column_not_charted():
    assert choose_chart(pd.DataFrame({"n": [1, 2, 3]})) is None


def test_two_numbers_not_charted():
    # e.g. month number + count: ambiguous, so keep the table
    assert choose_chart(pd.DataFrame({"month": [1, 2, 3], "orders": [5, 6, 7]})) is None


def test_two_texts_not_charted():
    assert choose_chart(pd.DataFrame({"a": ["x", "y"], "b": ["p", "q"]})) is None


def test_null_label_not_charted():
    assert choose_chart(pd.DataFrame({"state": ["SP", None], "n": [1, 2]})) is None


def test_all_null_numbers_not_charted():
    df = pd.DataFrame({"state": ["SP", "RJ"], "n": pd.Series([None, None], dtype=float)})
    assert choose_chart(df) is None


def test_empty_result_not_charted():
    assert choose_chart(pd.DataFrame({"state": [], "n": []})) is None


def test_boolean_is_not_a_number():
    assert choose_chart(pd.DataFrame({"state": ["SP", "RJ"], "flag": [True, False]})) is None

