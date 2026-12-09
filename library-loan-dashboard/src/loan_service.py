"""Loan status, overdue days, fines, member summaries, and KPIs."""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_cleaner import normalize_member_id

FINE_PER_DAY = 5  # rupees

STATUS_BORROWED = "Borrowed"
STATUS_OVERDUE = "Overdue"
STATUS_RETURNED_ON_TIME = "Returned on time"
STATUS_RETURNED_LATE = "Returned late"


def _resolve_as_of(as_of: date | None) -> pd.Timestamp:
    """Convert the injectable 'today' to a midnight Timestamp, defaulting to date.today()."""
    return pd.Timestamp(as_of if as_of is not None else date.today()).normalize()


def _effective_end_date(returned_date: pd.Series, as_of: pd.Timestamp) -> pd.Series:
    """Return returned_date where present, otherwise the as_of date."""
    return returned_date.fillna(as_of)


def _overdue_days(end_date: pd.Series, due_date: pd.Series) -> pd.Series:
    """Return whole days past the due date, never negative (due today = 0)."""
    return (end_date - due_date).dt.days.clip(lower=0).astype(int)


def _status(is_returned: pd.Series, is_late: pd.Series) -> pd.Series:
    """Assign exactly one of the four statuses from returned/late flags."""
    conditions = [
        is_returned & ~is_late,
        is_returned & is_late,
        ~is_returned & is_late,
    ]
    choices = [STATUS_RETURNED_ON_TIME, STATUS_RETURNED_LATE, STATUS_OVERDUE]
    return pd.Series(np.select(conditions, choices, default=STATUS_BORROWED), index=is_returned.index)


def compute_loan_details(df: pd.DataFrame, as_of: date | None = None) -> pd.DataFrame:
    """Return a copy of the loans with is_returned, overdue_days, status, and fine columns added."""
    details = df.copy()
    as_of_ts = _resolve_as_of(as_of)

    end_date = _effective_end_date(details["returned_date"], as_of_ts)
    is_late = end_date > details["due_date"]

    details["is_returned"] = details["returned_date"].notna()
    details["overdue_days"] = _overdue_days(end_date, details["due_date"])
    details["status"] = _status(details["is_returned"], is_late)
    details["fine"] = (details["overdue_days"] * FINE_PER_DAY).astype(int)
    return details


def summarize_members(details: pd.DataFrame) -> pd.DataFrame:
    """Return one row per member with total_loans, books_out, overdue, and total_fine."""
    summary = (
        details.assign(
            is_out=~details["is_returned"],
            is_overdue=details["status"].eq(STATUS_OVERDUE),
        )
        .groupby("member_id", as_index=False)
        .agg(
            total_loans=("book_id", "size"),
            books_out=("is_out", "sum"),
            overdue=("is_overdue", "sum"),
            total_fine=("fine", "sum"),
        )
        .sort_values("member_id")
        .reset_index(drop=True)
    )
    count_columns = ["total_loans", "books_out", "overdue", "total_fine"]
    summary[count_columns] = summary[count_columns].astype(int)
    return summary


def compute_kpis(details: pd.DataFrame) -> dict[str, int]:
    """Return headline totals as plain Python ints."""
    is_overdue = details["status"].eq(STATUS_OVERDUE)
    return {
        "total_members": int(details["member_id"].nunique()),
        "total_loans": int(len(details)),
        "books_out": int((~details["is_returned"]).sum()),
        "overdue_books": int(is_overdue.sum()),
        "total_fine": int(details["fine"].sum()),
        "overdue_only_fine": int(details.loc[is_overdue, "fine"].sum()),
    }


def filter_by_member(details: pd.DataFrame, member_id: str | None) -> pd.DataFrame:
    """Return loans for one member (case/whitespace-insensitive); blank or None returns all."""
    if member_id is None or str(member_id).strip() == "":
        return details.copy()
    target = normalize_member_id(member_id)
    return details[details["member_id"].eq(target)].reset_index(drop=True)


if __name__ == "__main__":
    from src.data_cleaner import clean_loans
    from src.data_loader import load_loans

    AS_OF = date(2026, 12, 9)
    csv_path = Path(__file__).resolve().parent.parent / "sample-loans.csv"

    loan_details = compute_loan_details(clean_loans(load_loans(str(csv_path))), as_of=AS_OF)

    pd.set_option("display.width", 140)
    pd.set_option("display.max_columns", None)

    print(f"=== Loan details as of {AS_OF} ===")
    print(loan_details[["member_id", "book_id", "due_date", "returned_date", "status", "overdue_days", "fine"]])
    print()
    print("=== Member summary ===")
    print(summarize_members(loan_details))
    print()
    print("=== KPIs ===")
    for key, value in compute_kpis(loan_details).items():
        print(f"{key:<18} {value}")
