# Minimal Power BI Dashboard: Build Guide

**Target:** `mockup.png`. **Canvas:** 1280 × 720 (the Power BI default, 16:9).
**Approach:** the white rounded card frames come from a background image. Every visual sits on top of a frame with a transparent background and no border, the same trick your reference dashboards use.

Every visual answers a different question, and no two visuals use the same column and measure pair.

| # | Visual | Answers | Fields |
|---|---|---|---|
| 1 | 5 KPI cards | Headline numbers | Total Products · Avg Price · Avg Rating · % High Rated · % Low Stock |
| 2 | Category bubble chart | SQL Q1: price and rating by category | category × Avg Price × Avg Rating, size = Total Products |
| 3 | Rating distribution | How ratings are spread | Stars × Total Products |
| 4 | Price band combo | SQL Q4 + Q6: band vs rating, share under £40 | price_band × Total Products + Avg Rating |
| 5 | Low-stock bar chart | SQL Q3: where to restock | category × Low Stock Books |
| 6 | Value picks table | SQL Q2: 5★ books priced below their category average | title, category, price, category avg, savings |
| 7 | Category Detail page (drill-through) | SQL Q5: price rank within a category | title × Price Rank |

---

## Step 0: Set up the page (5 minutes)

1. **Theme:** View → Themes ▾ → **Browse for themes** → `books_theme.json`.
2. **Background:** click an empty part of the canvas → Format page → **Canvas background** → Image → Browse → `background.png`. Set **Image fit: Fit** and **Transparency: 0%**.
3. **Wallpaper:** set the colour to `#F5F7FA`.
4. **Measures:** create everything in `measures.dax`. Most are measures; the last two are calculated columns.
5. **Sort the bands:** click `price_band` → Column tools → **Sort by column → Price Band Order**. This works now because Price Band Order is built from `price`.
6. **Remove unused tables:** delete or hide the `q*` tables. Everything now comes from `books_clean`, so all slicers filter every visual.

**Positioning visuals:** select a visual → Format → General → **Properties → Size and position**, then type the numbers from each section below as X, Y, Width, Height.

**For every visual:** set Background **off**, Border **off** and Shadow **off**. The theme already does this; check it if a visual looks boxed.

---

## Step 1: Header and slicers

| Item | X | Y | W | H | Settings |
|---|---|---|---|---|---|
| Title (Text box) | 16 | 12 | 640 | 52 | Line 1: "Product Pricing & Ratings Analytics", Segoe UI Bold 20, `#1F3A5F`. Line 2: "1,000 books · 50 categories · books.toscrape.com (practice data)", 11, `#6B7280` |
| Category slicer | 880 | 18 | 196 | 40 | Style: **Dropdown**. Header text "Category" at 9pt grey. Turn on Search. |
| Price band slicer | 1088 | 18 | 176 | 40 | Style: **Tile** (or the Button slicer). Header "Price band". Single select off. |

## Step 2: KPI cards (Card visual)

| Card | X | Y | W | H | Value | Value colour | Subtitle measure |
|---|---|---|---|---|---|---|---|
| Total Products | 26 | 76 | 224 | 84 | Total Products | `#1F3A5F` | Sub Total |
| Avg Price | 278 | 76 | 224 | 84 | Avg Price | `#1F3A5F` | Sub Price |
| Avg Rating | 530 | 76 | 224 | 84 | Avg Rating | `#1F3A5F` | Sub Rating |
| % High Rated | 782 | 76 | 224 | 84 | % High Rated | `#0F9D8A` teal | Sub High |
| % Low Stock | 1034 | 76 | 224 | 84 | % Low Stock | `#B45309` amber | Sub Low |

- **Callout value:** Segoe UI Semibold, size 24, **Display units: None**, left aligned.
- **Category label:** off. Instead, set the visual **Title** to the card name: 10pt, `#6B7280`, left aligned.
- **Subtitle:** Format → General → Title → **Subtitle → fx → Field value → the subtitle measure** at 9pt, `#9CA3AF`. With the newer **Card (new)** visual, you can add the subtitle measure as a **Reference label** instead, which puts it under the number exactly like the mockup.
- The coloured accent bar on the left of each card is already in the background image. Teal means good and amber means warning, matching the colour rules.

## Step 3: Category positioning bubble chart (Scatter chart)

**Position:** X 24 · Y 184 · W 464 · H 246

- **Fields:** Values = `category` · X axis = **Avg Price** · Y axis = **Avg Rating** · Size = **Total Products**.
- **Filter on this visual:** Total Products **is greater than or equal to 10**. That leaves 25 categories, the same as your README.
- **Markers:** one colour, `#2563EB` at about 70% transparency, so overlapping bubbles stay readable.
- **Analytics pane:**
  - X-axis constant line → Value **fx → Overall Avg Price**.
  - Y-axis constant line → Value **fx → Overall Avg Rating**.
  - Both lines: style **Dashed**, colour `#6B7280`, label on.
  - If your version has no fx button there, type **35.07** and **2.92**.
- **Axes:** X starts at 30, Y runs from 2.4 to 3.5, and gridlines are light.
- **Title:** "Category positioning: price vs rating". **Subtitle:** "Each bubble = a category with 10+ books · size = number of books".
- **Tooltips:** add Total Products and % Low Stock.

The dashed lines split the chart into four quadrants: value & well rated, premium & well rated, budget and premium-lower-rated. This one visual replaces your two separate category bar charts.

## Step 4: Rating distribution (Clustered column chart)

**Position:** X 516 · Y 184 · W 336 · H 246

- **Fields:** X axis = **Stars** (the calculated column) · Y axis = **Total Products**. Sort by Stars, ascending.
- **Columns:** Colors → **fx → Field value → Rating Colour**, so 4–5★ are teal and 1–3★ are grey.
- **Data labels:** on, 9pt, `#1F2937`. Turn off the Y axis and gridlines, because the labels already show the values.
- **Title:** "Rating distribution". **Subtitle:** "Teal = 4–5 ★ (high rated)".

## Step 5: Books and avg rating by price band (Line and clustered column chart)

**Position:** X 880 · Y 184 · W 376 · H 246

- **Fields:** X axis = **price_band** (now sorted Low → Medium → High) · Column y-axis = **Total Products** · Line y-axis = **Avg Rating**.
- **Columns:** Colors → **fx → Field value → Band Colour**. This gives a light → dark blue sequential scale.
- **Line:** colour `#374151`, **Interpolation: Linear**, markers on.
- **Secondary y-axis:** **Minimum 1, Maximum 5**. This stops a 0.13-star difference from looking dramatic.
- **Data labels:** on for both the columns and the line.
- **Title:** "Books and avg rating by price band". **Subtitle:** fx → **Band Subtitle**, which shows "59.7% of books cost under £40 · …" and updates with the filters.

## Step 6: Where to restock first (Clustered bar chart)

**Position:** X 24 · Y 458 · W 584 · H 238

- **Fields:** Y axis = `category` · X axis = **Low Stock Books**.
- **Filter on this visual:** category → **Top N 10 by Low Stock Books**. Sort descending.
- **Bars:** Colors → **fx → Field value → Low Stock Colour**. The highest bar becomes dark amber and the rest light amber, so the eye goes straight to "Default".
- **Data labels:** on. Turn off the X axis and gridlines.
- **Title:** "Where to restock first: low-stock books by category". **Subtitle:** "Books with ≤ 5 copies · top 10 categories".

## Step 7: Top value picks (Table)

**Position:** X 636 · Y 458 · W 620 · H 238

- **Columns, in this order** (double-click each one in the well to rename it):
  1. `title` → **Title**
  2. `category` → **Category**
  3. **Avg Price** → **Price**
  4. **Category Avg Price** → **Cat. avg**
  5. **Savings vs Category Avg** → **Savings**
  6. **Avg Rating** → **Rating**
- **Filters on this visual:**
  - `rating` **is 5** (basic filtering, tick 5).
  - **Savings vs Category Avg is greater than 0**.
  - `title` → **Top N 10 by Savings vs Category Avg**.
- **Sort:** Savings, descending. **Totals: off.**
- **Style preset:** Minimal. Grid: horizontal lines only, colour `#EEF1F5`. Column headers 9pt grey.
- **Cell elements → Savings → Font colour → Rules:** if the value is greater than 0, use `#0F9D8A`.
- **Title:** "Top value picks: 5 ★ books priced below their category average".

Because this table is built from `books_clean`, the Category and Price band slicers now filter it too.

## Step 8: Page 2, Category Detail (drill-through, for SQL Q5)

1. Add a new page called "Category Detail" with the same canvas background.
2. In the Visualizations pane → **Drill through** well, add `category`. Power BI adds a Back button automatically; put it at the top left.
3. Add a text-style card using **Selected Category**, 18pt, `#1F3A5F`, at the top.
4. Add a full-width **Table** with these columns: **Price Rank**, Title, Price (Avg Price), Rating (Avg Rating) and stock_count.
   - Sort by Price Rank.
   - On stock_count, add **Data bars** in light amber.
   - Price Rank uses dense ranking, so equal prices share a rank, exactly like `RANK()` in your SQL.
5. To use it, right-click any category on page 1 (a bubble, or a low-stock bar) → **Drill through → Category Detail**.

## Step 9: Final checks

- [ ] KPI values read 1,000 · £35.07 · 2.92 · 37.5% · 42.0%, matching your SQL and Python.
- [ ] Price bands appear in the order Low → Medium → High everywhere.
- [ ] Picking "Fantasy" in the slicer changes every visual, including the table.
- [ ] Only 4 colour meanings appear: blue = data, teal = good, amber = warning, grey = context.
- [ ] Save, then export: File → Export → **PDF**, or take a screenshot at 100% zoom. Save the image as `powerbi/screenshots/dashboard_overview.png`.
