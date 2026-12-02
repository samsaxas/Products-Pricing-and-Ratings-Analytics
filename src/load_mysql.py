"""
STEP 3 - LOAD INTO MYSQL
========================
What this script does (in simple words):
  1. Connects to MySQL using the credentials in your .env file
     (and creates the database if it does not exist yet).
  2. Runs sql/schema.sql to (re)create the two tables.
  3. Inserts every unique category into the categories table.
  4. Looks up each category's new ID and inserts all books into products.
  5. Prints row counts so you can check the load worked.

Run it from the project root folder:
    python src/load_mysql.py
"""

from pathlib import Path

import pandas as pd

from db import get_connection, read_sql_statements

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV = PROJECT_ROOT / "data" / "clean" / "books_clean.csv"
SCHEMA_SQL = PROJECT_ROOT / "sql" / "schema.sql"


def create_tables(cursor):
    """Run every statement in schema.sql (drops and recreates the tables)."""
    for statement in read_sql_statements(SCHEMA_SQL):
        cursor.execute(statement)
    print("Tables created: categories, products")


def load_categories(cursor, df):
    """Insert unique category names and return a {name: id} dictionary."""
    names = sorted(df["category"].unique())
    cursor.executemany(
        "INSERT INTO categories (category_name) VALUES (%s)",
        [(name,) for name in names],   # executemany wants a list of tuples
    )
    cursor.execute("SELECT category_id, category_name FROM categories")
    return {name: cat_id for cat_id, name in cursor.fetchall()}


def load_products(cursor, df, category_ids):
    """Insert every book, using the category ID instead of the category name."""
    rows = []
    for book in df.itertuples(index=False):
        rows.append((
            None if pd.isna(book.upc) else book.upc,
            book.title,
            category_ids[book.category],      # name -> foreign key ID
            float(book.price),
            int(book.rating),
            int(book.stock_count),
            book.price_band,
            book.product_url,
        ))

    cursor.executemany(
        """
        INSERT INTO products
            (upc, title, category_id, price, rating, stock_count, price_band, product_url)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        rows,
    )
    return len(rows)


def main():
    if not CLEAN_CSV.exists():
        raise SystemExit(f"Clean file not found: {CLEAN_CSV}\nRun  python src/clean.py  first.")

    df = pd.read_csv(CLEAN_CSV)
    print(f"Read {len(df)} rows from {CLEAN_CSV.name}")

    conn = get_connection(create_database=True)
    cursor = conn.cursor()
    try:
        create_tables(cursor)
        category_ids = load_categories(cursor, df)
        print(f"Inserted {len(category_ids)} categories")
        inserted = load_products(cursor, df, category_ids)
        print(f"Inserted {inserted} products")

        conn.commit()   # save everything in one go

        # Double-check what is really in the database now
        cursor.execute("SELECT COUNT(*) FROM categories")
        n_categories = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM products")
        n_products = cursor.fetchone()[0]
        print(f"\nCheck -> categories: {n_categories}, products: {n_products}")
    except Exception as error:
        conn.rollback()  # undo a half-finished load
        raise SystemExit(f"Load failed, changes rolled back. Details: {error}")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
