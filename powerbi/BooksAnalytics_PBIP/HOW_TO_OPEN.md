# Books Analytics: Power BI Project (PBIP)

## Open it
1. Unzip the whole folder. Keep the `.pbip` file and both `BooksAnalytics.*` folders together.
2. Double-click **BooksAnalytics.pbip** (needs a recent Power BI Desktop).
3. Click **Refresh** on the Home ribbon. The 1,000 books are stored inside the model, so no file path or data source setup is needed.
4. **File → Save** keeps it as a project. Use **File → Save as → .pbix** if you also want a single file.

## What's inside
- **Overview page:**
  - 5 KPI cards
  - Category positioning (price vs rating)
  - Rating distribution
  - Books and avg rating by price band
  - Where to restock first
  - Top value picks
  - Category and Price band slicers
- **Category Detail page:** pick a category to see its books ranked by price (SQL Q5).
- **33 DAX measures**, grouped in display folders: KPIs, Subtitles, Price bands, Category bubble, Low stock, Value picks, Colours, Category detail.

## Expected numbers after Refresh
Total Products 1,000 · Avg Price £35.07 · Avg Rating 2.92 · % High Rated 37.5% · % Low Stock 42.0% · 59.7% of books under £40.

## Optional 30-second finishing touch
The bubble chart's dashed average lines are added through the Analytics pane: Analytics → **X-axis constant line** at 35.07 and **Y-axis constant line** at 2.92, both dashed grey. The measures `Overall Avg Price` and `Overall Avg Rating` hold these values.

## If something looks off
- **Desktop says it can't open the project:** update Power BI Desktop. Older builds need File → Options → Preview features → **Power BI Project (.pbip) save option** and **Store reports using enhanced metadata format (PBIR)** turned on.
- **Visuals show "Can't display the visual" before Refresh:** that's expected. Click Refresh.
- **A colour or format didn't apply:** select the visual and set it in the Format pane. The data and measures are unaffected.
