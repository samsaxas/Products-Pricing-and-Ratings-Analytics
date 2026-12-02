"""
STEP 2 - CLEANING
=================
What this script does (in simple words):
  1. Reads the raw scraped file data/raw/books_raw.csv
  2. Fixes the messy columns:
       price        "£51.77"                    -> 51.77
       star_rating  "Three"                     -> 3
       availability "In stock (22 available)"   -> stock_count = 22
  3. Removes duplicate books and handles missing values.
  4. Tidies text (extra spaces) and category names.
  5. Adds helper columns: price_band (Low / Medium / High), in_stock, low_stock.
  6. Prints a short cleaning log and saves data/clean/books_clean.csv

Run it from the project root folder:
    python src/clean.py
"""

import re
import string
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "books_raw.csv"
CLEAN_CSV = PROJECT_ROOT / "data" / "clean" / "books_clean.csv"

# Words used by the site for star ratings
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

# Price band limits (in GBP, the site's currency).
# Prices on the site run from about £10 to £60, so we split them into
# three equal-width bands. Change these if you want different bands.
LOW_MAX = 20.0      # price <  20       -> Low
MEDIUM_MAX = 40.0   # 20 <= price < 40  -> Medium, 40 and above -> High

# A book counts as "low stock" when this many copies or fewer are left.
# (sql/analysis_queries.sql uses the same number - keep them in sync.)
LOW_STOCK_THRESHOLD = 5


# ----------------------------------------------------------------------
# Small helper functions - each one cleans ONE thing
# ----------------------------------------------------------------------
def clean_price(value):
    """'£51.77' -> 51.77. Returns None if no number is found."""
    if pd.isna(value):
        return None
    # Keep only digits and the decimal point (removes £, Â, spaces, ...)
    number = re.sub(r"[^0-9.]", "", str(value))
    return float(number) if number else None


def clean_rating(value):
    """'Three' -> 3. Returns None for unknown words."""
    if pd.isna(value):
        return None
    return RATING_MAP.get(str(value).strip().title())


def extract_stock_count(value):
    """'In stock (22 available)' -> 22, 'Out of stock' -> 0, missing -> None."""
    if pd.isna(value):
        return None
    match = re.search(r"\((\d+) available\)", str(value))
    if match:
        return int(match.group(1))
    if "out of stock" in str(value).lower():
        return 0
    return None


def clean_text(value):
    """Trim spaces at the ends and collapse repeated spaces inside."""
    if pd.isna(value):
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def get_price_band(price):
    """Put a price into the Low / Medium / High bucket."""
    if price < LOW_MAX:
        return "Low"
    if price < MEDIUM_MAX:
        return "Medium"
    return "High"


# ----------------------------------------------------------------------
# Main cleaning steps
# ----------------------------------------------------------------------
def clean_books(df):
    """Return (cleaned DataFrame, log dict with what happened)."""
    log = {"rows_before": len(df)}

    # 1) Tidy text columns
    for col in ["title", "category", "product_url", "upc"]:
        df[col] = df[col].apply(clean_text)
    # Standardize category names: "sequential art" / "Sequential  Art" -> "Sequential Art"
    # (string.capwords keeps apostrophes right: "children's" -> "Children's")
    df["category"] = df["category"].apply(lambda s: string.capwords(s) if isinstance(s, str) else s)

    # 2) Convert the messy columns into numbers
    df["price"] = df["price"].apply(clean_price)
    df["rating"] = df["star_rating"].apply(clean_rating)
    df["stock_count"] = df["availability"].apply(extract_stock_count)

    # 3) Count missing values BEFORE we fix them (for the log)
    key_cols = ["title", "category", "price", "rating", "stock_count", "product_url"]
    log["nulls_before"] = df[key_cols].isna().sum().to_dict()

    # 4) Remove duplicates.
    #    Two books can share a title, so we use the product URL as the unique key.
    before = len(df)
    df = df.drop_duplicates(subset=["product_url"], keep="first")
    log["duplicates_removed"] = before - len(df)

    # 5) Handle missing values
    #    - No title, price, rating or URL -> the row is not usable, drop it.
    #    - No category -> label it "Unknown" (we still keep the book).
    #    - No stock info -> assume 0 (unknown stock is treated as not available).
    before = len(df)
    df = df.dropna(subset=["title", "price", "rating", "product_url"])
    log["rows_dropped_missing"] = before - len(df)

    log["category_filled"] = int(df["category"].isna().sum())
    df["category"] = df["category"].fillna("Unknown")

    log["stock_filled"] = int(df["stock_count"].isna().sum())
    df["stock_count"] = df["stock_count"].fillna(0)

    # 6) Correct data types
    df["rating"] = df["rating"].astype(int)
    df["stock_count"] = df["stock_count"].astype(int)
    df["price"] = df["price"].round(2)

    # 7) Add helper columns for analysis and Power BI
    df["price_band"] = df["price"].apply(get_price_band)
    df["in_stock"] = (df["stock_count"] > 0).astype(int)                     # 1 = yes, 0 = no
    df["low_stock"] = (df["stock_count"] <= LOW_STOCK_THRESHOLD).astype(int)  # 1 = 5 or fewer left

    # 8) Keep only the columns we need, in a sensible order
    df = df[[
        "upc", "title", "category", "price", "rating", "stock_count",
        "in_stock", "low_stock", "price_band", "product_url",
    ]].reset_index(drop=True)

    log["rows_after"] = len(df)
    return df, log


def print_cleaning_log(log, df):
    """Show a short, readable summary of what the cleaning did."""
    print("\n========== CLEANING LOG ==========")
    print(f"Rows before cleaning      : {log['rows_before']}")
    print(f"Duplicates removed        : {log['duplicates_removed']}")
    print(f"Rows dropped (missing key): {log['rows_dropped_missing']}")
    print(f"Missing categories filled : {log['category_filled']}  (set to 'Unknown')")
    print(f"Missing stock filled      : {log['stock_filled']}  (set to 0)")
    print(f"Rows after cleaning       : {log['rows_after']}")
    print("\nMissing values found before fixing:")
    for col, count in log["nulls_before"].items():
        print(f"  {col:<12} {count}")
    print("\nQuick check of the clean data:")
    print(f"  Categories : {df['category'].nunique()}")
    print(f"  Price range: £{df['price'].min():.2f} - £{df['price'].max():.2f}")
    print(f"  Price bands: {df['price_band'].value_counts().to_dict()}")
    print(f"  Ratings    : {df['rating'].value_counts().sort_index().to_dict()}")
    print("==================================\n")


def main():
    if not RAW_CSV.exists():
        raise SystemExit(f"Raw file not found: {RAW_CSV}\nRun  python src/scrape.py  first.")

    raw = pd.read_csv(RAW_CSV)
    clean, log = clean_books(raw.copy())
    print_cleaning_log(log, clean)

    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEAN_CSV, index=False)
    print(f"Saved {len(clean)} rows to {CLEAN_CSV}")


if __name__ == "__main__":
    main()
