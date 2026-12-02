"""
README helper: fill in the "Key insights" table from your own results
====================================================================
What this script does (in simple words):
  1. Reads the CSVs that export_powerbi.py saved in powerbi/.
  2. Pulls out the exact facts each pending README row needs.
  3. Prints ready-to-paste Markdown rows, so every number in the README
     comes from YOUR run (nothing typed by hand, nothing invented).

Run it from the project root folder (after export_powerbi.py):
    python src/summarize_insights.py
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PBI = PROJECT_ROOT / "powerbi"

# Categories with very few books can have extreme averages by chance
# (one £59 book = "most expensive category"). We flag them, and we use
# only categories with at least this many books for the "rank" findings.
MIN_BOOKS = 10


def load(name):
    """Read one exported CSV, with a clear message if it is missing."""
    path = PBI / f"{name}.csv"
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run  python src/export_powerbi.py  first.")
    return pd.read_csv(path)


def describe_strength(r):
    """Turn a correlation number into plain words."""
    size = abs(r)
    if size < 0.1:
        word = "no meaningful"
    elif size < 0.3:
        word = "a weak"
    elif size < 0.5:
        word = "a moderate"
    else:
        word = "a strong"
    direction = "positive" if r > 0 else "negative"
    if word == "no meaningful":
        return "no meaningful relationship"
    return f"{word} {direction} relationship"


def q1_rows():
    q1 = load("q1_category_price_rating")
    big = q1[q1["product_count"] >= MIN_BOOKS]

    top = big.sort_values("avg_price", ascending=False).iloc[0]
    low = big.sort_values("avg_price").iloc[0]
    row_price = (
        f"| 1 | Most / least expensive category | Among categories with {MIN_BOOKS}+ books: "
        f"most expensive is **{top['category_name']}** (avg £{top['avg_price']:.2f}, "
        f"{int(top['product_count'])} books); cheapest is **{low['category_name']}** "
        f"(avg £{low['avg_price']:.2f}, {int(low['product_count'])} books). |"
    )

    # Correlation across categories (each category = one point)
    r_cat = big["avg_price"].corr(big["avg_rating"])
    # Correlation across individual books (each book = one point)
    books = pd.read_csv(PBI / "books_clean.csv")
    r_book = books["price"].corr(books["rating"])
    row_corr = (
        f"| 1 | Do pricier categories rate higher? | "
        f"Correlation between category avg price and avg rating: **r = {r_cat:.2f}** "
        f"({describe_strength(r_cat)}, {len(big)} categories with {MIN_BOOKS}+ books). "
        f"At book level: **r = {r_book:.2f}** ({describe_strength(r_book)}). |"
    )

    small = q1[q1["product_count"] < MIN_BOOKS]
    note = (f"Note: {len(small)} of {len(q1)} categories have fewer than {MIN_BOOKS} books, "
            "so their averages are not reliable.")
    return [row_price, row_corr], note


def q2_row():
    q2 = load("q2_top_value_products")
    picks = q2.head(3)
    items = "; ".join(
        f"*{r.title}* ({r.category_name}, {int(r.rating)}★, £{r.price:.2f} vs "
        f"category avg £{r.avg_category_price:.2f})"
        for r in picks.itertuples()
    )
    return (f"| 2 | Example value picks | Top 3 of {len(q2)}: {items}. |")


def q3_row():
    q3 = load("q3_low_stock_by_category")
    total_at_risk = int(q3["at_risk_total"].sum())
    total_out = int(q3["out_of_stock"].sum())
    if total_at_risk == 0:
        return ("| 3 | Category with most low-stock items | No book has 5 or fewer copies "
                "in this snapshot, so no category is at risk. |")
    top = q3.sort_values(["at_risk_total", "at_risk_pct"], ascending=False).iloc[0]
    return (
        f"| 3 | Category with most low-stock items | **{top['category_name']}**: "
        f"{int(top['at_risk_total'])} of {int(top['product_count'])} books "
        f"({top['at_risk_pct']:.1f}%) have 5 or fewer copies. Catalogue-wide: "
        f"{total_at_risk} low-stock books, {total_out} out of stock. |"
    )


def q4_row():
    q4 = load("q4_price_band_rating").set_index("price_band")
    parts = []
    for band, label in [("Low", "Low (< £20)"), ("Medium", "Medium (£20–40)"),
                        ("High", "High (≥ £40)")]:
        if band in q4.index:
            r = q4.loc[band]
            parts.append(f"{label}: {int(r['product_count'])} books, avg rating "
                         f"**{r['avg_rating']:.2f}**, {r['high_rated_pct']:.1f}% rated 4–5★")
    spread = q4["avg_rating"].max() - q4["avg_rating"].min()
    return (f"| 4 | Price band vs rating | {' · '.join(parts)}. "
            f"Gap between best and worst band: {spread:.2f} stars. |")


def main():
    corr_rows, note = q1_rows()
    rows = corr_rows + [q2_row(), q3_row(), q4_row()]
    print("\n--- Paste these rows into the README table (replace the pending ones) ---\n")
    for row in rows:
        print(row)
    print(f"\n{note}\n")


if __name__ == "__main__":
    main()