"""Normalize member IDs, parse mixed-format dates, and remove duplicate loan rows."""

from datetime import datetime
from pathlib import Path

import pandas as pd

MEMBER_ID_CORRECTIONS = {"M014": "M14"}

ISO_FORMAT = "%Y-%m-%d"
DAY_FIRST_FORMAT = "%d/%m/%Y"

REQUIRED_DATE_COLUMNS = ("borrowed_date", "due_date")
OPTIONAL_DATE_COLUMNS = ("returned_date",)


def _is_blank(value: object) -> bool:
    """Return True if the value is None, NaN, or an empty/whitespace-only string."""
    return value is None or (not isinstance(value, str) and pd.isna(value)) or str(value).strip() == ""


def normalize_member_id(member_id: str) -> str:
    """Strip and uppercase a member ID, then apply the explicit typo corrections."""
    cleaned = str(member_id).strip().upper()
    return MEMBER_ID_CORRECTIONS.get(cleaned, cleaned)


def parse_date(value: str) -> pd.Timestamp:
    """Parse a YYYY-MM-DD or DD/MM/YYYY string strictly; blank returns pd.NaT."""
    if _is_blank(value):
        return pd.NaT

    text = str(value).strip()
    if "-" in text:
        fmt = ISO_FORMAT
    elif "/" in text:
        fmt = DAY_FIRST_FORMAT
    else:
        raise ValueError(f"Invalid date: {value!r}")

    try:
        return pd.Timestamp(datetime.strptime(text, fmt))
    except ValueError as exc:
        raise ValueError(f"Invalid date: {value!r}") from exc


def _parse_date_column(series: pd.Series, column: str, required: bool) -> pd.Series:
    """Parse every value in a date column, reporting the row number and column on failure."""
    parsed = []
    for position, value in enumerate(series.tolist()):
        row_label = f"row {position + 1} (CSV line {position + 2})"
        if required and _is_blank(value):
            raise ValueError(f"Missing required date in column '{column}' at {row_label}")
        try:
            parsed.append(parse_date(value))
        except ValueError as exc:
            raise ValueError(f"{exc} in column '{column}' at {row_label}") from exc
    return pd.to_datetime(pd.Series(parsed, index=series.index, dtype="datetime64[ns]"))


def clean_loans(df: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of the loans DataFrame with normalized IDs, parsed dates, and no duplicates."""
    original_columns = list(df.columns)
    cleaned = df.copy()

    cleaned["member_id"] = cleaned["member_id"].map(normalize_member_id)
    cleaned["book_id"] = cleaned["book_id"].astype(str).str.strip()

    for column in REQUIRED_DATE_COLUMNS:
        cleaned[column] = _parse_date_column(cleaned[column], column, required=True)
    for column in OPTIONAL_DATE_COLUMNS:
        cleaned[column] = _parse_date_column(cleaned[column], column, required=False)

    cleaned = cleaned.drop_duplicates().reset_index(drop=True)
    return cleaned[original_columns]


if __name__ == "__main__":
    from src.data_loader import load_loans

    csv_path = Path(__file__).resolve().parent.parent / "sample-loans.csv"
    raw = load_loans(str(csv_path))
    result = clean_loans(raw)

    pd.set_option("display.width", 120)
    pd.set_option("display.max_columns", None)

    print(f"Original row count: {len(raw)}")
    print(f"Cleaned row count:  {len(result)}")
    members = sorted(result["member_id"].unique())
    print(f"Unique members:     {len(members)} ({', '.join(members)})")
    print()
    print(result)
