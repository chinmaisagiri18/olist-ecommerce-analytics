# Building the Tableau dashboard (works on Mac)

Tool: **Tableau Public** (free, macOS and Windows). Time needed: about 2 hours.

## 1. Install Tableau Public

1. Download Tableau Public from <https://public.tableau.com/app/discover> (Create > Download
   Tableau Public) and sign up for a free profile.
2. Install the `.dmg` and open Tableau Public.

Note: Tableau Public saves workbooks to your public profile, which is what you want for a
portfolio. The Olist data is already public, so that's fine.

## 2. Get the data

Either run `python run_pipeline.py` from the repo root, or just `python src/04_export_tableau.py`
if the database already exists. This writes two files to `data/tableau/`:

| File | Grain | Rows | What it holds |
|---|---|---|---|
| `orders.csv` | one order | 99,441 | order values, delivery, review, customer location, cohort, RFM segment |
| `order_items.csv` | one item line | 112,650 | product category, seller, price |

They come from the SQL views in [sql/03_tableau_views.sql](../sql/03_tableau_views.sql).

## 3. Connect and relate the two files

1. Start page > Connect > **To a File > Text file** > pick `data/tableau/orders.csv`.
2. From the left pane, drag `order_items.csv` onto the canvas next to `orders.csv`.
   Tableau creates a **relationship** (the "noodle"). Click it and make sure it is
   `Order Id = Order Id`.
3. Check data types on the Data Source page (click the icon above each column):
   - Purchase Date, First Order Date: **Date**; Purchase Ts: **Date & Time**
   - Customer State: Geographic Role **State/Province**; Customer Country: **Country/Region**
   - Customer Lat / Lng: Geographic Role **Latitude** / **Longitude**
   - Cohort Month, Purchase Month: **String** (they sort correctly as text)
   - Months Since First, Purchase Hour: **Number (whole)**
4. Go to Sheet 1.

Why a relationship and not a join: the two files have different grains. A relationship lets
Tableau aggregate each table at its own level, so order revenue isn't double-counted when
you add item fields to a view.

## 4. Add the colour palettes (optional but recommended)

Copy [Preferences.tps](Preferences.tps) to
`~/Documents/My Tableau Public Repository/Preferences.tps` (in Finder: Go > Home > Documents),
then restart Tableau Public. "Olist Categorical", "Olist Blue Sequential" and
"Olist Early-Late Diverging" now appear in Edit Colors.

## 5. Create the calculated fields

Create the fields in [calculated_fields.md](calculated_fields.md). Start with the Sales and
Delivery sections; the rest can be added as you reach those dashboards.

## 6. Build the dashboards

Follow [dashboard_spec.md](dashboard_spec.md): four dashboards (Executive overview, Sales and
products, Delivery and customer experience, Customers and retention) plus an optional story.

## 7. Check your numbers

With no filters applied, your KPI tiles should match the SQL results:

| Measure | Expected |
|---|---|
| Revenue | R$15,740,217 |
| Orders | 98,199 |
| Customers | 94,983 |
| Avg Order Value | R$160.29 |
| Product Revenue | R$13,494,401 |
| Items Sold | 112,101 |
| Late Delivery Rate | 6.8% |
| Avg Delivery Days | 12.6 |
| Avg Review Score | 4.09 (all orders) |
| Lifetime Repeat Rate | 3.0% |
| Revenue YoY Growth (Jan-Aug) | +140% (R$3.58M to R$8.60M) |

If a number is off, the usual cause is a field typed as text, or the relationship joining on
the wrong column.

## 8. Publish

File > **Save to Tableau Public As...**, give it a name, and it opens in your browser. On the
workbook's page, open the settings and turn on "Show Viz on Profile". Then copy the link and a
screenshot into the main README.
