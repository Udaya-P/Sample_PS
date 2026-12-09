"""Load the raw library loans CSV without letting Pandas guess types."""

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["member_id", "book_id", "borrowed_date", "due_date", "returned_date"]


def _validate_columns(df: pd.DataFrame) -> None:
    """Raise ValueError naming any required columns missing from the DataFrame."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")


def _strip_cells(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of the DataFrame with leading/trailing whitespace removed from every cell."""
    return df.apply(lambda col: col.astype(str).str.strip())


def load_loans(path: str) -> pd.DataFrame:
    """Read the loans CSV as raw strings, strip whitespace, and validate the schema."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Loans file not found: {file_path.resolve()}")

    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    df.columns = [str(col).strip() for col in df.columns]
    _validate_columns(df)
    return _strip_cells(df)
