"""
STEP 5 - EXPORT DATA FOR POWER BI
=================================
What this script does (in simple words):
  1. Reads sql/analysis_queries.sql and finds each query by its
     "-- @name: ..." line.
  2. Runs every query on your MySQL database.
  3. Saves each result as a CSV in the powerbi/ folder
     (e.g. powerbi/q1_category_price_rating.csv).
  4. Copies the cleaned data to powerbi/books_clean.csv - this is the
     main table for the dashboard.

Run it from the project root folder (after load_mysql.py):
    python src/export_powerbi.py
"""

import shutil
from pathlib import Path

import pandas as pd

from db import get_connection

PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUERIES_SQL = PROJECT_ROOT / "sql" / "analysis_queries.sql"
CLEAN_CSV = PROJECT_ROOT / "data" / "clean" / "books_clean.csv"
POWERBI_DIR = PROJECT_ROOT / "powerbi"

NAME_MARKER = "-- @name:"


def read_named_queries(sql_path):
    """Return a dict {query_name: sql_text} from the analysis file.

    A new query starts at every "-- @name:" line. Other comment lines are skipped.
    """
    queries = {}
    current_name = None
    for line in Path(sql_path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith(NAME_MARKER):
            current_name = stripped[len(NAME_MARKER):].strip()
            queries[current_name] = []
        elif stripped.startswith("--") or current_name is None:
            continue                     # skip comments and the file header
        else:
            queries[current_name].append(line)

    # Join the lines and remove the final ";" (the driver does not need it)
    return {name: "\n".join(lines).strip().rstrip(";") for name, lines in queries.items()}


def run_query(conn, sql):
    """Run one query and return the result as a pandas DataFrame."""
    cursor = conn.cursor()
    try:
        cursor.execute(sql)
        columns = [col[0] for col in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=columns)
    finally:
        cursor.close()


def main():
    POWERBI_DIR.mkdir(exist_ok=True)

    queries = read_named_queries(QUERIES_SQL)
    print(f"Found {len(queries)} queries in {QUERIES_SQL.name}\n")

    conn = get_connection()
    try:
        for name, sql in queries.items():
            try:
                result = run_query(conn, sql)
                out_path = POWERBI_DIR / f"{name}.csv"
                result.to_csv(out_path, index=False)
                print(f"  OK  {name:<30} {len(result):>5} rows -> {out_path.name}")
            except Exception as error:   # one bad query should not stop the others
                print(f"  ERR {name:<30} {error}")
    finally:
        conn.close()

    # The cleaned dataset is the main fact table in Power BI
    if CLEAN_CSV.exists():
        shutil.copy(CLEAN_CSV, POWERBI_DIR / "books_clean.csv")
        print("\n  OK  books_clean.csv copied for Power BI")
    else:
        print("\n  WARNING: books_clean.csv not found - run src/clean.py first")


if __name__ == "__main__":
    main()
