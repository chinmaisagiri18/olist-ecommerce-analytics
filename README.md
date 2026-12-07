# Olist E-commerce Analytics: SQL + Python + Tableau

In this project I analysed ~100k real (anonymised) orders from Olist, the largest
department-store marketplace in Brazil (Sep 2016 to Oct 2018). I wanted to answer a
simple business question: **what drives revenue and customer satisfaction, and where
should the company focus to grow?**

I built the full pipeline: ingesting and cleaning the raw data in **Python**, modelling it
as a **SQL** star schema, analysing it with SQL window functions and pandas, and visualising
the results in an interactive **Tableau** dashboard.

**Live dashboard:** [Tableau Public](https://public.tableau.com/views/Olist_Dashboard_17966155080130/OlistDashboard) · **Findings:** [reports/findings.md](reports/findings.md)

## What I found

Full write-up: [reports/findings.md](reports/findings.md) · Statistical tests: [analysis/README.md](analysis/README.md)

- **Strong growth, then a plateau.** R$15.7M revenue from 98k orders. Jan to Aug 2018
  revenue was up 140% on the same months of 2017, but monthly revenue flattened at around
  R$1.07M through 2018. Black Friday 2017 was the biggest month (+53% on October).
- **Late delivery is the main cause of bad reviews.** Orders delivered early average
  4.3 stars; orders 8+ days late average 1.7, and 79% of those reviews are 1 or 2 stars.
- **Customers rarely come back.** Only 3% of customers ever placed a second order, even
  though repeat customers are worth almost twice as much (R$309 vs R$161).
- **Revenue is spread across categories but concentrated in sellers.** It takes 18 of 74
  categories to reach 80% of revenue, while the top quarter of sellers make 87% of it.
- **Logistics vary a lot by region.** São Paulo customers wait 8.8 days on average; in
  much of the Northeast it is 18 to 21 days, with late rates up to 21%.

![Delivery vs reviews](reports/figures/03_delivery_vs_reviews.png)

**My recommendations:** fix logistics in the Northeast and Rio de Janeiro first, tighten
delivery estimates where the network reliably beats them, and launch a second-purchase
programme aimed at high-value one-time buyers.

## How I built it

```
Olist public CSVs (9 tables)
        │  src/01_ingest.py          download
        ▼
data/raw/*.csv
        │  src/02_clean_load.py      clean, conform, build star schema, FK checks
        ▼
SQLite  data/db/olist.db  (sql/01_schema.sql)
        │  sql/analysis/*.sql        10 analysis queries (CTEs, window functions)
        │  src/03_analysis.py        KPIs, cohorts, RFM, charts, findings.md
        │  sql/03_tableau_views.sql  reporting views
        │  src/04_export_tableau.py  export views to CSV
        ▼
data/tableau/*.csv  ──►  Tableau Public dashboard
```

### 1. Data cleaning (Python, pandas)

The raw data needed real work before it could be trusted. Every decision is logged in
[reports/data_quality.md](reports/data_quality.md). The main ones:

- Olist gives each *order* its own customer id, so I collapsed 99,441 ids into 96,096 real
  customers. Without this, repeat-purchase analysis is impossible.
- Removed 551 duplicate reviews (kept the latest per order) and 261k duplicate geolocation rows.
- Added English names for two categories missing from the translation table, and labelled
  610 uncategorised products as "Unknown".
- Defined revenue consistently as item price + freight on orders that were not canceled or unavailable.
- Validated the load with referential-integrity and totals checks in
  [sql/02_data_quality_checks.sql](sql/02_data_quality_checks.sql) (all pass).

### 2. Data model (SQL star schema)

| Table | Grain | Rows |
|---|---|---|
| `fact_orders` | one order | 99,441 |
| `fact_order_items` | one item line | 112,650 |
| `fact_payments` | one payment | 103,886 |
| `fact_reviews` | one review per order | 98,673 |
| `dim_customer` | one real customer | 96,096 |
| `dim_product` | one product | 32,951 |
| `dim_seller` | one seller | 3,095 |
| `dim_date` | one day | 1,096 |

### 3. SQL analysis

| Query | Technique | Question |
|---|---|---|
| [01_monthly_kpis](sql/analysis/01_monthly_kpis.sql) | `LAG`, rolling `AVG OVER` | Revenue, AOV and MoM growth |
| [02_category_pareto](sql/analysis/02_category_pareto.sql) | `RANK`, running `SUM OVER` | Which categories make 80% of revenue? |
| [03_delivery_vs_reviews](sql/analysis/03_delivery_vs_reviews.sql) | `CASE` bucketing | How does lateness hit reviews? |
| [04_state_performance](sql/analysis/04_state_performance.sql) | conditional aggregation | Revenue and logistics by state |
| [05_seller_scorecard](sql/analysis/05_seller_scorecard.sql) | `NTILE` | Seller concentration vs quality |
| [06_cohort_retention](sql/analysis/06_cohort_retention.sql) | multi-CTE cohort logic | Do customers come back? |
| [07_rfm_segments](sql/analysis/07_rfm_segments.sql) | `NTILE` scoring | RFM customer segments |
| [08_payment_mix](sql/analysis/08_payment_mix.sql) | window share of total | Payment methods and instalments |
| [09_repeat_customers](sql/analysis/09_repeat_customers.sql) | window share of total | One-time vs repeat value |
| [10_weekday_hour_heatmap](sql/analysis/10_weekday_hour_heatmap.sql) | date parts | When do people shop? |

The queries are written for SQLite and port to PostgreSQL or SQL Server by swapping the
date functions.

### 4. Python analysis and charts

[src/03_analysis.py](src/03_analysis.py) runs every query, adds cohort and RFM analysis in
pandas, draws the charts in [reports/figures](reports/figures), and generates the findings
report directly from the data so the numbers always match.

| | |
|---|---|
| ![Monthly revenue](reports/figures/01_monthly_revenue.png) | ![Top categories](reports/figures/02_top_categories.png) |
| ![Cohort retention](reports/figures/04_cohort_retention.png) | ![Delivery by state](reports/figures/07_delivery_by_state.png) |

### 5. Statistical testing

To check that the delivery finding is more than a descriptive pattern, I tested it formally in
[analysis/](analysis/README.md) with a Welch t-test, a one-way ANOVA across delay buckets and an OLS
regression with controls (SciPy, statsmodels), including assumption checks and effect sizes.
Late delivery costs about **1.5 stars** after controlling for order size, freight, delivery time,
region and month (95% CI 1.46 to 1.57), and raises the odds of a 1-2 star review about 8 times.

### 6. Tableau dashboard

I built the reporting layer as two SQL views ([sql/03_tableau_views.sql](sql/03_tableau_views.sql)):
one row per order with customer, cohort and RFM attributes, and one row per item with product and
seller attributes. In Tableau they are joined with a relationship on `order_id`, so each table
aggregates at its own grain and order revenue is never double-counted.

The Tableau dashboard puts the main story on one page:

- **Headline KPIs:** revenue, orders, late-delivery rate and repeat-customer rate.
- **Monthly revenue:** growth through 2017, then a plateau.
- **Review score by delivery timing:** from 4.3 stars when early to 1.7 when 8+ days late.
- **Late rate by state:** the 10 worst states, led by the Northeast.
- **Repeat vs one-time customers:** revenue per customer, and customers by RFM segment.

[tableau/dashboard_spec.md](tableau/dashboard_spec.md) lays out a fuller four-page version
(executive overview, sales and products, delivery, retention) as the next iteration.

Supporting files are in [tableau/](tableau): the [calculated fields](tableau/calculated_fields.md)
(including LOD expressions for cohort size and table calculations for the Pareto), the
[dashboard spec](tableau/dashboard_spec.md), a colour-blind-safe [palette](tableau/Preferences.tps)
and a [build guide](tableau/README.md) with the numbers I validated the dashboard against.

## Run it yourself

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_pipeline.py          # downloads ~120 MB, then runs in about 30 seconds
```

Each step can also be run on its own (`python src/02_clean_load.py`, etc.).

## Repo layout

```
├── run_pipeline.py
├── requirements.txt
├── src/            01_ingest, 02_clean_load, 03_analysis, 04_export_tableau, config
├── sql/            01_schema.sql, 02_data_quality_checks.sql, 03_tableau_views.sql, analysis/*.sql
├── tableau/        README, calculated_fields.md, dashboard_spec.md, Preferences.tps
├── analysis/       delivery_review_stats.py, README (statistical report), figures/
├── reports/        findings.md, data_quality.md, figures/*.png, tables/*.csv
└── data/           raw/, db/, tableau/   (generated by the pipeline, not committed)
```

## Tools

Python (pandas, NumPy, Matplotlib, SciPy, statsmodels) · SQL (SQLite: CTEs, window functions, views) · Tableau Public (LOD expressions, table calculations, parameters, dashboard actions)

## Data source

[Brazilian E-Commerce Public Dataset by Olist](https://github.com/olist/work-at-olist-data),
released by Olist under CC BY-NC-SA 4.0. Customer and seller identities are anonymised by Olist.
