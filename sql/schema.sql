-- =====================================================================
-- STEP 3 - DATABASE SCHEMA
-- Two tables in a simple "star" shape:
--   categories (1)  ----<  products (many)
-- One category has many products; each product belongs to one category.
--
-- src/load_mysql.py runs this file automatically.
-- You can also run it by hand in MySQL Workbench after selecting your database.
-- Requires MySQL 8.0+ (needed later for window functions).
-- =====================================================================

-- Drop in child -> parent order so the foreign key does not block us.
-- This makes the load script safe to re-run (it rebuilds from scratch).
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;

-- Lookup table: one row per category
CREATE TABLE categories (
    category_id   INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE
);

-- Fact table: one row per book
CREATE TABLE products (
    product_id   INT AUTO_INCREMENT PRIMARY KEY,
    upc          VARCHAR(32),                      -- the site's own product code
    title        VARCHAR(500)  NOT NULL,
    category_id  INT           NOT NULL,
    price        DECIMAL(8, 2) NOT NULL,           -- in GBP
    rating       TINYINT       NOT NULL,           -- 1 to 5 stars
    stock_count  INT           NOT NULL DEFAULT 0,
    price_band   VARCHAR(10)   NOT NULL,           -- Low / Medium / High (set in clean.py)
    product_url  VARCHAR(500)  NOT NULL UNIQUE,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories (category_id),
    CONSTRAINT chk_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT chk_price  CHECK (price >= 0)
);

-- Indexes on the columns we filter / group by most often
CREATE INDEX idx_products_category ON products (category_id);
CREATE INDEX idx_products_price_band ON products (price_band);
