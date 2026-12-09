"""Streamlit dashboard for library loans and fines (presentation only; logic lives in src/)."""

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from src.data_cleaner import MEMBER_ID_CORRECTIONS, clean_loans
from src.data_loader import load_loans
from src.loan_service import (
    FINE_PER_DAY,
    compute_kpis,
    compute_loan_details,
    filter_by_member,
    summarize_members,
)

CSV_PATH = Path(__file__).parent / "sample-loans.csv"
NOT_RETURNED = "—"


@st.cache_data
def load_data(path: str) -> tuple[pd.DataFrame, int]:
    """Load and clean the loans CSV; return the cleaned rows and the raw row count."""
    raw = load_loans(path)
    return clean_loans(raw), len(raw)


def format_currency(amount: int) -> str:
    """Format a rupee amount like ₹310."""
    return f"₹{amount:,}"


def format_dates(series: pd.Series) -> pd.Series:
    """Format datetimes as YYYY-MM-DD, showing a dash for missing values."""
    return series.dt.strftime("%Y-%m-%d").fillna(NOT_RETURNED)


def render_sidebar() -> tuple[date, str]:
    """Draw the sidebar controls and return the chosen as-of date and member search."""
    st.sidebar.header("Filters")
    as_of = st.sidebar.date_input("As of", value=date.today())
    member_query = st.sidebar.text_input("Member ID", placeholder="e.g. M12 (blank = all)")
    st.sidebar.caption(
        f"Fine: Rs {FINE_PER_DAY} per day late. "
        "Totals include returned-late and currently overdue books."
    )
    return as_of, member_query


def render_kpis(kpis: dict[str, int]) -> None:
    """Show the headline metrics in one row."""
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Books currently out", kpis["books_out"])
    col2.metric("Overdue books", kpis["overdue_books"])
    col3.metric("Total outstanding fine", format_currency(kpis["total_fine"]))
    col4.metric("Fine on currently overdue books", format_currency(kpis["overdue_only_fine"]))


def render_member_summary(summary: pd.DataFrame) -> None:
    """Show the per-member summary table and a fine-per-member bar chart."""
    st.subheader("Member-wise summary")
    display = summary.rename(
        columns={
            "member_id": "Member ID",
            "total_loans": "Total loans",
            "books_out": "Books out",
            "overdue": "Overdue",
            "total_fine": "Total fine",
        }
    )
    st.dataframe(
        display,
        hide_index=True,
        column_config={"Total fine": st.column_config.NumberColumn(format="₹%d")},
    )
    st.caption("Total fine per member (₹)")
    st.bar_chart(summary.set_index("member_id")["total_fine"])


def render_loan_details(details: pd.DataFrame) -> None:
    """Show one row per loan with formatted dates, status, and fine."""
    st.subheader("Loan details")
    display = pd.DataFrame(
        {
            "Member ID": details["member_id"],
            "Book ID": details["book_id"],
            "Borrowed": format_dates(details["borrowed_date"]),
            "Due": format_dates(details["due_date"]),
            "Returned": format_dates(details["returned_date"]),
            "Status": details["status"],
            "Overdue days": details["overdue_days"],
            "Fine (₹)": details["fine"],
        }
    )
    st.dataframe(
        display,
        hide_index=True,
        column_config={"Fine (₹)": st.column_config.NumberColumn(format="₹%d")},
    )


def render_data_quality(raw_count: int, clean_count: int) -> None:
    """Show raw vs cleaned row counts and the cleaning steps applied."""
    corrections = ", ".join(f"{old} → {new}" for old, new in MEMBER_ID_CORRECTIONS.items())
    with st.expander("Data quality"):
        st.write(f"Raw rows: **{raw_count}** · Cleaned rows: **{clean_count}**")
        st.caption(
            f"Member ID corrections applied: {corrections}. "
            "Exact duplicate rows were removed after normalizing IDs and dates. "
            "Dates in YYYY-MM-DD and DD/MM/YYYY were both parsed."
        )


def main() -> None:
    """Build the dashboard page."""
    st.set_page_config(page_title="Library Loan Dashboard", layout="wide")
    st.title("Library Loan Dashboard")

    try:
        loans, raw_count = load_data(str(CSV_PATH))
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    as_of, member_query = render_sidebar()
    details = filter_by_member(compute_loan_details(loans, as_of=as_of), member_query)

    if details.empty:
        st.info(f"No loans found for member '{member_query.strip()}'.")
    else:
        render_kpis(compute_kpis(details))
        render_member_summary(summarize_members(details))
        render_loan_details(details)

    render_data_quality(raw_count, len(loans))


main()
