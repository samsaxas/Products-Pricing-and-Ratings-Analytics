# Power BI Dashboard Guide

## 1. Load the data

1. Open Power BI Desktop and choose **Get Data → Text/CSV**.
2. Load `powerbi/books_clean.csv` (your main table; it has one row per book).
3. Optional: load the `q1_...` to `q6_...` CSVs too. They're handy for checking that your visuals match the SQL results, and for building quick tables.
4. In Power Query, check the data types:
   - `price` → Decimal Number
   - `rating`, `stock_count`, `in_stock`, `low_stock` → Whole Number
   - everything else → Text
5. Rename the table to `books_clean` if Power BI gave it another name. The DAX below uses that name.

### Sort the price bands correctly (Low → Medium → High)

Power BI sorts text alphabetically (High, Low, Medium). To fix that, add this **calculated column**:

```DAX
Price Band Order =
SWITCH (
    TRUE (),
    books_clean[price] < 20, 1,
    books_clean[price] < 40, 2,
    3
)
```

Then select the `price_band` column and choose **Column tools → Sort by column → Price Band Order**.

## 2. DAX measures for the KPI cards

Create these with **Modeling → New measure**. Putting them in a separate "Measures" table keeps things tidy.

```DAX
Total Products =
COUNTROWS ( books_clean )
```

```DAX
Avg Price =
AVERAGE ( books_clean[price] )
```
Format it as currency (£) with 2 decimals.

```DAX
Avg Rating =
AVERAGE ( books_clean[rating] )
```
Format it with 2 decimals.

```DAX
Low Stock Products =
CALCULATE (
    COUNTROWS ( books_clean ),
    books_clean[stock_count] <= 5      -- same threshold as clean.py and the SQL
)
```

```DAX
% Low Stock =
DIVIDE ( [Low Stock Products], [Total Products], 0 )
```
Format it as a percentage. `DIVIDE` returns 0 rather than an error when a filter leaves no products.

### Optional extra measures

```DAX
Out of Stock Products =
CALCULATE ( COUNTROWS ( books_clean ), books_clean[in_stock] = 0 )
```

```DAX
% High Rated (4-5 stars) =
DIVIDE (
    CALCULATE ( COUNTROWS ( books_clean ), books_clean[rating] >= 4 ),
    [Total Products],
    0
)
```

```DAX
Price vs Overall Avg =
[Avg Price] - CALCULATE ( [Avg Price], ALL ( books_clean ) )
```
When you filter to a category, this shows how much more or less expensive that category is than the whole catalogue.

## 3. Suggested layout (one page, 16:9)

```
+--------------------------------------------------------------------------+
|  Product Pricing & Ratings Analytics          [Category ▼] [Price band ▼] |
+-----------------+-----------------+-----------------+--------------------+
| Total Products  |   Avg Price     |   Avg Rating    |   % Low Stock      |
|    (card)       |    (card)       |    (card)       |     (card)         |
+-----------------+-----------------+-----------------+--------------------+
|  Avg Price by Category              |  Avg Rating by Category            |
|  (bar chart, top 15, sorted desc)   |  (bar chart, same order)           |
+-------------------------------------+------------------------------------+
|  Price vs Rating                    |  Products by Price Band            |
|  (scatter: x = price, y = rating,   |  (column chart + Avg Rating line,  |
|   details = title, legend = band)   |   i.e. a combo chart)              |
+-------------------------------------+------------------------------------+
|  Low-stock items by Category (bar)  |  Top value picks (table from Q2)   |
+-------------------------------------+------------------------------------+
```

| Visual | Fields |
|---|---|
| KPI cards | `Total Products`, `Avg Price`, `Avg Rating`, `% Low Stock` |
| Avg Price by Category | Clustered bar. Y = `category`, X = `Avg Price`. Use a Top N filter of 15 so the chart stays readable (there are about 50 categories). |
| Avg Rating by Category | Clustered bar. Y = `category`, X = `Avg Rating`. |
| Price vs Rating | Scatter chart. X = `price` (set to *Don't summarize*), Y = `rating` (*Don't summarize*), Values/Details = `title`, Legend = `price_band`. Ratings are whole numbers, so the dots form 5 rows. Turning on transparency makes the crowded spots visible. |
| Products by Price Band | Line and clustered column chart. X = `price_band`, Column = `Total Products`, Line = `Avg Rating`. |
| Low-stock by Category | Bar chart. Y = `category`, X = `Low Stock Products`, Top N = 10. |
| Value picks | Table built from `q2_top_value_products.csv`. |
| Slicers | `category` (dropdown, with search turned on) and `price_band` (buttons). |

**Design tips:** stick to one accent colour plus grey, give every chart a title that states the takeaway, and line the visuals up on a grid. When you're done, save screenshots to `powerbi/screenshots/` (for example `dashboard_overview.png`) and link them from the README.
