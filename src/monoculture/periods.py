# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Time periods for the panel."""
from __future__ import annotations
import datetime as dt


def make_periods(y0: int, y1: int, unit: str = "half_year", today: dt.date | None = None,
                 lag_days: int = 90):
    """Return [(label, start, end)] of complete periods. Periods that end
    less than `lag_days` before today are dropped (indexing lag)."""
    today = today or dt.date.today()
    cutoff = today - dt.timedelta(days=lag_days)
    out = []
    for y in range(y0, y1 + 1):
        if unit == "year":
            spans = [(f"{y}", dt.date(y, 1, 1), dt.date(y, 12, 31))]
        else:
            spans = [(f"{y}H1", dt.date(y, 1, 1), dt.date(y, 6, 30)),
                     (f"{y}H2", dt.date(y, 7, 1), dt.date(y, 12, 31))]
        for lab, s, e in spans:
            if e <= cutoff:
                out.append((lab, s, e))
    return out


def period_of(date: dt.date, unit: str = "half_year") -> str:
    if unit == "year":
        return f"{date.year}"
    return f"{date.year}H{1 if date.month <= 6 else 2}"


def period_index(label: str) -> float:
    """Numeric time (years) for a period label, e.g. 2022H2 -> 2022.5."""
    if "H" in label:
        y, h = label.split("H")
        return int(y) + (0.5 if h == "2" else 0.0)
    return float(label)
