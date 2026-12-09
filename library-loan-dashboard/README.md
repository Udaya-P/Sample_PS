# Library Loan Dashboard

A small Python + Pandas + Streamlit dashboard that tracks library loans and late fines.
It loads `sample-loans.csv` and cleans it: fixes the member ID typo, parses two date
formats, and drops duplicate rows. It then works out each loan's status, days overdue
and fine (₹5 per day late) as of a chosen date. The dashboard shows headline numbers,
a per-member summary and loan-level details, and can be filtered by member ID.

## Project structure

```
library-loan-dashboard/
├── sample-loans.csv          Input data (not modified by the code)
├── app.py                    Streamlit dashboard (presentation only)
├── src/
│   ├── __init__.py           Marks src as a package
│   ├── data_loader.py        Reads the CSV as strings and validates the columns
│   ├── data_cleaner.py       Fixes member IDs, parses dates strictly, removes duplicates
│   └── loan_service.py       Status, overdue days, fines, member summary, KPIs, filter
├── tests/
│   ├── __init__.py           Marks tests as a package
│   ├── test_data_cleaner.py  Placeholder (tests coming soon)
│   └── test_loan_service.py  Placeholder (tests coming soon)
├── requirements.txt          pandas, streamlit, pytest
└── .gitignore                Python, virtual environment and editor files to ignore
```

## Setup

Requires Python 3.10+. Run from inside `library-loan-dashboard/`:

```bash
# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate

# Windows
python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
```

## Run the app

```bash
streamlit run app.py
```

Opens at http://localhost:8501. Use the sidebar to pick the "As of" date and filter by member ID.

## Check the cleaner and the service

```bash
python -m src.data_cleaner   # raw vs cleaned row counts, unique members, cleaned table
python -m src.loan_service   # loan details, member summary and KPIs as of 2026-12-09
```

## Tests

Coming soon.

## Key assumptions

- Member ID typos are fixed with an explicit lookup table (`M014` → `M14`).
- Dates must be `YYYY-MM-DD` or `DD/MM/YYYY`. Anything else stops the load with an error naming the row and column.
- An empty `returned_date` means the book is still out.
- Duplicates are rows that match on all five fields after cleaning.
- Fine = ₹5 × days late. A book due today is not overdue.
- Total fine includes both returned-late and currently overdue books, because the data has no payment records.

The full list will be in `SUBMIT.md`.
