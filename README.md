# Product Pricing and Ratings Analytics

An end-to-end data analytics project. It **scrapes** product data from the web, **cleans** it with Pandas, **stores** it in MySQL, **analyzes** it with SQL (joins, CTEs, window functions) and **visualizes** it in Power BI.

**Tech stack:** Python (requests, BeautifulSoup, Pandas) · MySQL 8 · SQL · Power BI · python-dotenv

---

## Problem statement

An online bookstore wants to understand its catalogue so it can price, promote and restock smarter. The business questions are:

1. Which categories are priced highest, and are they also rated highest?
2. Which highly rated products are priced below their category average (good "value picks" to promote)?
3. Which categories carry the most low-stock items and need restocking first?
4. Do more expensive products get better ratings?
5. How are products ranked by price inside each category?
6. How is the catalogue spread across price bands?

## Pipeline

```mermaid
flowchart LR
    A[books.toscrape.com<br/>50 listing pages] -->|requests + BeautifulSoup<br/>src/scrape.py| B[data/raw/<br/>books_raw.csv]
    B -->|Pandas<br/>src/clean.py| C[data/clean/<br/>books_clean.csv]
    C -->|mysql-connector<br/>src/load_mysql.py| D[(MySQL<br/>categories + products)]
    D -->|sql/analysis_queries.sql<br/>src/export_powerbi.py| E[powerbi/*.csv]
    E --> F[Power BI dashboard]
```

## Project structure

```
Products-Pricing-and-Ratings-Analytics/
├── data/
│   ├── raw/                 # books_raw.csv (scraped, untouched)
│   └── clean/               # books_clean.csv (cleaned)
├── src/
│   ├── scrape.py            # Step 1: web scraping
│   ├── clean.py             # Step 2: data cleaning
│   ├── db.py                # shared MySQL connection helper
│   ├── load_mysql.py        # Step 3: create tables + load data
│   └── export_powerbi.py    # Step 5: run queries, export CSVs
├── sql/
│   ├── schema.sql           # table design
│   └── analysis_queries.sql # Step 4: 6 business queries
├── powerbi/
│   ├── dashboard_guide.md   # layout + DAX measures
│   └── screenshots/
├── logs/                    # scrape.log
├── .env.example
├── requirements.txt
└── README.md
```

## Database design

```mermaid
erDiagram
    categories ||--o{ products : contains
    categories {
        int category_id PK
        varchar category_name
    }
    products {
        int product_id PK
        varchar upc
        varchar title
        int category_id FK
        decimal price
        tinyint rating
        int stock_count
        varchar price_band
        varchar product_url
    }
```

## How to run

**Prerequisites:** Python 3.10+, MySQL 8.0+ (window functions need version 8), and Power BI Desktop.

```bash
# 0. Set up (one time)
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Mac/Linux
pip install -r requirements.txt
copy .env.example .env           # then edit .env with your MySQL user/password

# 1. Scrape (about 10-15 minutes, ~1,050 polite requests)
python src/scrape.py

# 2. Clean
python src/clean.py

# 3. Load into MySQL (creates the database and tables)
python src/load_mysql.py

# 4. Analyze: open sql/analysis_queries.sql in MySQL Workbench and run each query

# 5. Export query results + clean data for Power BI
python src/export_powerbi.py
```

Then build the dashboard by following [`powerbi/dashboard_guide.md`](powerbi/dashboard_guide.md).

## What each step does

| Step | Script | What happens |
|---|---|---|
| 1. Scrape | `src/scrape.py` | Follows the "next" links through every listing page and opens every product page. Collects title, category, price, rating, stock text, UPC and URL. Uses a User-Agent header, waits 0.5 s between requests, retries failed requests up to 3 times and logs to `logs/scrape.log`. |
| 2. Clean | `src/clean.py` | `£51.77 → 51.77`, `"Three" → 3`, `"In stock (22 available)" → 22`. Removes duplicate URLs, handles missing values, tidies text and adds `price_band` (Low < £20, Medium £20–40, High ≥ £40), `in_stock` and `low_stock` (≤ 5 copies). Prints a cleaning log. |
| 3. Load | `src/load_mysql.py` | Reads credentials from `.env`, runs `schema.sql`, inserts the categories, maps each book to its `category_id` and bulk-inserts the products in one transaction. |
| 4. Analyze | `sql/analysis_queries.sql` | Six commented queries using JOIN, GROUP BY, CTE, `CASE`, `RANK()`, `ROW_NUMBER()` and `SUM() OVER()`. |
| 5. Export | `src/export_powerbi.py` | Runs each query and saves the results to `powerbi/q*.csv`, plus a copy of the clean dataset. |

## Key insights

| # | Question | Finding (from my run) |
|---|---|---|
| — | Records scraped / after cleaning | **1,000 books scraped from 50 listing pages; 1,000 kept after cleaning.** There were no duplicates and no missing values. The books span **50 categories**, priced from **£10.00 to £59.99**. |
| — | Rating distribution | 1★: 226 · 2★: 196 · 3★: 203 · 4★: 179 · 5★: 196. The ratings are spread fairly evenly; 1★ is the most common rating and 4★ the least common. |
| 1 | Most / least expensive category | Among categories with 10+ books, the most expensive is **Travel** (avg £39.79, 11 books) and the cheapest is **Food And Drink** (avg £31.41, 30 books). |
| 1 | Do pricier categories rate higher? | **No.** The correlation between a category's average price and its average rating is only **r = 0.15** (weak), across 25 categories with 10+ books. For individual books it's **r = 0.03**, which means no relationship at all. |
| 2 | Example value picks | All top picks are 5★ and priced far below their category average. Examples: *Every Heart a Doorway* (Fantasy, £12.16 vs £39.59 avg), *Princess Between Worlds* (Fantasy, £13.34 vs £39.59 avg) and *An Abundance of Katherines* (Young Adult, £10.00 vs £35.45 avg). |
| 3 | Category with most low-stock items | **Default** has 61 of its 152 books (40.1%) at 5 or fewer copies. Across the catalogue, **420 books (42%) are low stock**, and none are out of stock. |
| 4 | Price band vs rating | Low (< £20): avg **2.96★**, 38.3% rated 4–5★ · Medium (£20–40): avg **2.85★**, 34.4% · High (≥ £40): avg **2.98★**, 40.2%. The gap between the best and worst band is just **0.13 stars**, so there is no meaningful link between price and rating. |
| 6 | Share of books under £40 | **59.7%** (597 of 1,000 books: 196 Low + 401 Medium). The other **40.3%** are priced at £40 or more. |

<!-- > Note: 25 of the 50 categories have fewer than 10 books, so their category averages are not reliable. Those categories are left out of the rankings above.

**Recommendations**

1. **Don't use price as a sign of quality, and promote the value picks.** Price and rating are almost unrelated (r = 0.03 per book, and only a 0.13-star gap between price bands). So the 5★ books priced far below their category average are the best candidates for "great value" promotions.
2. **Restock now, starting with "Default".** 42% of the catalogue (420 books) has 5 or fewer copies left. "Default" is the biggest problem, with 61 low-stock books, so it should be restocked first.
3. **Fix the category structure.** "Default" is the largest category (152 books), but it's really the site's catch-all label for books that weren't given a proper category, and half of all categories have fewer than 10 books. Moving the Default books into real categories, and merging the tiny ones, would make category-level reporting and stock planning more reliable.

*These findings come from a practice website with generated data. They show the analysis method, not real market behaviour.* -->


## Dashboard

<!-- Replace with your own screenshots after building the dashboard -->
[alt text](image-1.png)
![alt text](image-2.png)
![alt text](image-3.png)
<!-- ![Category drill-down](powerbi/screenshots/category_view.png) -->

## Skills demonstrated

- Web scraping with pagination, polite request handling, retries and logging
- Data cleaning: regex extraction, type conversion, deduplication, handling missing values, feature engineering
- Relational design (primary and foreign keys, constraints, indexes) and transactional bulk loading
- SQL: joins, aggregations, CTEs, conditional aggregation, window functions
- Power BI: DAX measures, KPI cards and interactive slicers
- Keeping credentials out of code with `.env`

## Limitations

- **Practice data:** [books.toscrape.com](https://books.toscrape.com) is a sandbox site built for scraping practice. Its prices, ratings and stock levels are generated for demonstration, so the insights show the **method**, not real market behaviour.
- **Single snapshot:** the data comes from one scrape, so there is no history of price or stock changes over time.
- **No sales data:** ratings and stock are stand-ins. Real demand (units sold, revenue) isn't available.
- **Fixed thresholds:** the price bands (£20 / £40) and the low-stock threshold (≤ 5) are my own choices and can be changed in `src/clean.py`.
- **Currency:** prices are in GBP (£) as shown on the site, with no conversion.
