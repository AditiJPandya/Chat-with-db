"""Chart-selection rule (decision D9). Pure function: no Streamlit here, so it is
easy to unit test.

Draw a chart only when it will be readable:
  - exactly 2 columns: one label (text or date) and one number
  - 2 to 50 rows (one row is not a chart; too many rows is unreadable)
Dates (or text that looks like a year-month) -> line chart, otherwise -> bar chart.
Anything else -> None, and the app shows only the table.
"""
import re
from dataclasses import dataclass

import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype

MIN_ROWS = 2
MAX_ROWS = 50
_DATE_LIKE = re.compile(r"^\d{4}-\d{2}(-\d{2})?")  # '2017-01' or '2017-01-31 ...'


@dataclass
class ChartChoice:
    kind: str  # "bar" or "line"
    x: str     # label column
    y: str     # numeric column


def _is_number(series: pd.Series) -> bool:
    return is_numeric_dtype(series) and not is_bool_dtype(series) and series.notna().any()


def _is_time(series: pd.Series) -> bool:
    if is_datetime64_any_dtype(series):
        return True
    values = series.dropna().astype(str)
    return len(values) > 0 and values.map(lambda v: bool(_DATE_LIKE.match(v))).all()


def choose_chart(df: pd.DataFrame) -> ChartChoice | None:
    """Return how to chart this result, or None if it should stay a table."""
    if df.shape[1] != 2 or not (MIN_ROWS <= len(df) <= MAX_ROWS):
        return None

    first, second = df.columns
    if _is_number(df[second]) and not _is_number(df[first]):
        label, value = first, second
    elif _is_number(df[first]) and not _is_number(df[second]):
        label, value = second, first
    else:
        return None  # two numbers (e.g. month number + count) or two texts: not charted

    if df[label].isna().any():
        return None  # a NULL label would draw a nameless bar

    return ChartChoice("line" if _is_time(df[label]) else "bar", label, value)
