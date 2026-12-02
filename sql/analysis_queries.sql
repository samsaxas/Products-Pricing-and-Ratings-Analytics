-- =====================================================================
-- STEP 4 - SQL ANALYSIS
-- Run these in MySQL Workbench (one at a time) or let
-- src/export_powerbi.py run them all and save each result as a CSV.
--
-- Each query starts with a line "-- @name: <file_name>".
-- export_powerbi.py uses that name for the CSV file, so keep the format.
--
-- Requires MySQL 8.0+ (CTEs with WITH, and window functions with OVER).
-- Prices are in GBP. "Low stock" = 5 or fewer copies (same as clean.py).
-- =====================================================================


-- ---------------------------------------------------------------------
-- Q1. Average price and average rating by category
-- Concepts: JOIN, GROUP BY, aggregate functions
-- Business insight: shows which categories are premium-priced and whether
--   higher prices come with higher customer ratings.
-- ---------------------------------------------------------------------
-- @name: q1_category_price_rating
SELECT
    c.category_name,
    COUNT(*)                  AS product_count,
    ROUND(AVG(p.price), 2)    AS avg_price,
    ROUND(AVG(p.rating), 2)   AS avg_rating,
    MIN(p.price)              AS min_price,
    MAX(p.price)              AS max_price
FROM products AS p
JOIN categories AS c ON c.category_id = p.category_id
GROUP BY c.category_name
ORDER BY avg_price DESC;


-- ---------------------------------------------------------------------
-- Q2. Top 10 best-rated products priced below their category average
-- Concepts: CTE, JOIN, filtering against an aggregate
-- Business insight: these are "value picks" (high rating, below-average
--   price) - good candidates for promotions and featured placements.
-- ---------------------------------------------------------------------
-- @name: q2_top_value_products
WITH category_avg AS (
    SELECT category_id, AVG(price) AS avg_category_price
    FROM products
    GROUP BY category_id
)
SELECT
    p.title,
    c.category_name,
    p.price,
    ROUND(ca.avg_category_price, 2)              AS avg_category_price,
    ROUND(ca.avg_category_price - p.price, 2)    AS savings_vs_avg,
    p.rating
FROM products AS p
JOIN category_avg AS ca ON ca.category_id = p.category_id
JOIN categories   AS c  ON c.category_id  = p.category_id
WHERE p.price < ca.avg_category_price
ORDER BY p.rating DESC,          -- best rated first
         savings_vs_avg DESC,    -- tie-break: the biggest bargain first
         p.title
LIMIT 10;


-- ---------------------------------------------------------------------
-- Q3. Categories with the most low-stock or out-of-stock items
-- Concepts: conditional aggregation with SUM(CASE ...)
-- Business insight: tells the buying team which categories need
--   restocking first to avoid lost sales.
-- ---------------------------------------------------------------------
-- @name: q3_low_stock_by_category
SELECT
    c.category_name,
    COUNT(*)                                                     AS product_count,
    SUM(CASE WHEN p.stock_count = 0 THEN 1 ELSE 0 END)           AS out_of_stock,
    SUM(CASE WHEN p.stock_count BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS low_stock,
    SUM(CASE WHEN p.stock_count <= 5 THEN 1 ELSE 0 END)          AS at_risk_total,
    ROUND(100 * SUM(CASE WHEN p.stock_count <= 5 THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                 AS at_risk_pct
FROM products AS p
JOIN categories AS c ON c.category_id = p.category_id
GROUP BY c.category_name
ORDER BY at_risk_total DESC, at_risk_pct DESC;


-- ---------------------------------------------------------------------
-- Q4. Price band vs. average rating
-- Concepts: GROUP BY on a derived column, FIELD() for custom sort order
-- Business insight: checks whether customers rate expensive books higher -
--   if not, premium pricing is not buying better satisfaction.
-- ---------------------------------------------------------------------
-- @name: q4_price_band_rating
SELECT
    price_band,
    COUNT(*)                 AS product_count,
    ROUND(AVG(rating), 2)    AS avg_rating,
    ROUND(AVG(price), 2)     AS avg_price,
    SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END)                 AS high_rated_count,
    ROUND(100 * SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                 AS high_rated_pct
FROM products
GROUP BY price_band
ORDER BY FIELD(price_band, 'Low', 'Medium', 'High');


-- ---------------------------------------------------------------------
-- Q5. Rank products by price within each category
-- Concepts: window functions RANK() and ROW_NUMBER() with PARTITION BY
--   RANK()       -> equal prices share a rank, then it skips (1, 1, 3)
--   ROW_NUMBER() -> always unique (1, 2, 3), ties broken by title
-- Business insight: shows each category's price ladder, so you can spot
--   the flagship (rank 1) and entry-level items at a glance.
-- ---------------------------------------------------------------------
-- @name: q5_price_rank_in_category
SELECT
    c.category_name,
    p.title,
    p.price,
    p.rating,
    RANK()       OVER (PARTITION BY c.category_name ORDER BY p.price DESC)          AS price_rank,
    ROW_NUMBER() OVER (PARTITION BY c.category_name ORDER BY p.price DESC, p.title) AS price_row_number
FROM products AS p
JOIN categories AS c ON c.category_id = p.category_id
ORDER BY c.category_name, price_row_number;


-- ---------------------------------------------------------------------
-- Q6. Running (cumulative) count of products by price band
-- Concepts: window function SUM() OVER (ORDER BY ...) on top of a GROUP BY
-- Business insight: shows what share of the catalogue sits at or below each
--   price level, e.g. "X% of books cost less than £40".
-- ---------------------------------------------------------------------
-- @name: q6_cumulative_by_price_band
WITH band_counts AS (
    SELECT
        price_band,
        FIELD(price_band, 'Low', 'Medium', 'High') AS band_order,
        COUNT(*) AS product_count
    FROM products
    GROUP BY price_band
)
SELECT
    price_band,
    product_count,
    SUM(product_count) OVER (ORDER BY band_order)                       AS cumulative_count,
    ROUND(100 * SUM(product_count) OVER (ORDER BY band_order)
              / SUM(product_count) OVER (), 1)                          AS cumulative_pct
FROM band_counts
ORDER BY band_order;
