# Tableau dashboard spec: Olist sales and operations

Four dashboards, each made of the worksheets listed under it. Build each worksheet first,
then drag them onto the dashboard. Fields in *italics* are calculated fields from
[calculated_fields.md](calculated_fields.md).

**Dashboard size:** Fixed, 1366 x 768 (fits a laptop browser on Tableau Public).
**Colours:** the palettes in [Preferences.tps](Preferences.tps): one blue for single-series
charts, sequential blue for maps and heatmaps, red only for "late".
**Filters on every dashboard** (top row; right-click > Apply to Worksheets > All Using This Data Source):
Purchase Date (range, default 1 Jan 2017 to 31 Aug 2018), Customer Region, Product Category, Payment Type.

---

## Dashboard 1: Executive overview

*How is the business doing, and is it growing?*

```
+---------------------------------------------------------------------------+
| Olist sales overview, 2017-2018                 [filters] [Select Metric] |
+-----------+-----------+-----------+-----------+-----------+---------------+
| Revenue   | YoY growth| Orders    | Avg order | Avg review| Late delivery |
|           | (Jan-Aug) |           | value     |           | rate          |
+-----------+-----------+-----------+-----------+-----------+---------------+
| Monthly trend (line, Selected Metric)       | Revenue by state (map)      |
+---------------------------------------------+-----------------------------+
| Top 10 categories (bar)                     | Payment mix (bar)           |
+---------------------------------------------+-----------------------------+
```

| Worksheet | Build |
|---|---|
| KPI tiles (6 sheets) | Put the measure on Text, large font (28pt) with a small label under it: *Revenue*, *Revenue YoY Growth*, *Orders*, *Avg Order Value*, *Avg Review Score*, *Late Delivery Rate* (colour and shape by *Late Rate Status*) |
| Monthly trend | Columns: MONTH(Purchase Date) continuous. Rows: *Selected Metric*. Filter *In Analysis Window* = True. Mark: Line. Annotate Nov 2017 "Black Friday" (right-click point > Annotate > Point) |
| Revenue by state | Double-click Customer State (set Geographic Role > State/Province; Customer Country as Country/Region). Mark: Map. Colour: *Revenue* with Olist Blue Sequential. Tooltip: *Orders*, *Avg Delivery Days*, *Late Delivery Rate* |
| Top 10 categories | Rows: Product Category. Columns: *Product Revenue*. Filter Product Category > Top > By field > Top 10 by Product Revenue. Sort descending. Label: *Category Revenue Share* |
| Payment mix | Rows: Payment Type. Columns: *Revenue*. Label: percent of total (quick table calc) |

**Action:** Dashboard > Actions > Add Action > Filter: source = Revenue by state, run on Select,
targets = all other sheets. Clicking a state then filters the whole page.

---

## Dashboard 2: Sales and products

*What sells, when, and through which sellers?*

| Worksheet | Build |
|---|---|
| Category Pareto | Columns: Product Category sorted by *Product Revenue* desc. Rows: *Product Revenue* (bars). Second chart below it (not a dual axis): *Cumulative Revenue Share* as a line with a reference line at 80% |
| Category table | Rows: Product Category. Measure Names / Values: *Product Revenue*, *Items Sold*, *Avg Item Price*, *Avg Review Score*, *Category Rank* |
| Price vs satisfaction | Scatter: Columns *Avg Item Price*, Rows *Avg Review Score*, Detail Product Category, Size *Product Revenue*. Label only the top 5 |
| When customers buy | Highlight table: Rows Purchase Weekday (sort by Purchase Weekday Num), Columns Purchase Hour (discrete), Colour *Orders* (Olist Blue Sequential), Mark: Square |
| Top 20 sellers | Rows: Seller Id, Seller State. Text: *Product Revenue*, *Orders*, *Avg Review Score*, *Late Delivery Rate*. Filter Seller Id Top 20 by Product Revenue |

---

## Dashboard 3: Delivery and customer experience

*Are we delivering on our promise, and what does lateness cost us?*

| Worksheet | Build |
|---|---|
| KPI tiles | *Avg Delivery Days*, *Avg Promised Days*, *On-time Delivery Rate*, *Avg Review Score*, *% Negative Reviews* |
| Review by delay (headline chart) | Columns: Delay Bucket (excluding "Not delivered"). Rows: *Avg Review Score*. Colour: Delivery Status (On time = blue, Late = red). Label the bars. Title: "Late deliveries cut reviews from 4.3 to 1.7 stars" |
| Late rate by state | Rows: Customer State Name sorted by *Late Delivery Rate*. Columns: *Late Delivery Rate*. Filter *Orders* >= 300. Colour + shape by *Late Rate Status* |
| Late rate over time | Line: MONTH(Purchase Date) vs *Late Delivery Rate*, *In Analysis Window* = True, constant reference line at 7% |
| Delivery vs review by state | Scatter: *Avg Delivery Days* vs *Avg Review Score*, Detail Customer State, Size *Orders* |

---

## Dashboard 4: Customers and retention

*Who are our customers and do they come back?*

| Worksheet | Build |
|---|---|
| KPI tiles | *Customers*, *New Customers*, *Returning Customer Rate*, *Lifetime Repeat Rate*, *Revenue per Customer* |
| RFM segments | Rows: Rfm Segment sorted by *Revenue*. Columns: *Revenue*. Tooltip *Customers*. A second sheet beside it with *Customers* (two sheets, not a dual axis) |
| Cohort retention | Rows: Cohort Month. Columns: Months Since First (discrete; filter 1 to 12). Colour + Text: *Cohort Retention* (Olist Blue Sequential). Mark: Square. Filter Cohort Month 2017-01 to 2018-07 |
| New vs returning | Columns: MONTH(Purchase Date). Rows: *New Customers* and *Returning Customers* as two stacked area panes or side-by-side small multiples |
| Customers by region | Rows: Customer Region. Columns: *Customers*. Tooltip *Revenue per Customer* |

---

## Story (optional, good for a portfolio)

Story > New Story with 4 points, one per dashboard, each with a one-line takeaway caption:

1. "Revenue grew 140% year on year, then plateaued at about R$1.07M a month."
2. "No single category dominates: 18 of 74 make up 80% of revenue."
3. "Late deliveries are the biggest cause of bad reviews."
4. "Only 3% of customers ever buy twice: retention is the growth lever."

## Design rules

- One accent colour for single-series charts; red only for "late"/"off target", always with a label or shape.
- No dual-axis charts: two measures with different units go in two sheets.
- Titles state the takeaway, not just the metric.
- At most six sheets per dashboard plus the filter row.
