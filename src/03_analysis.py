"""Step 3: run the SQL analysis queries, add Python analysis and charts, write findings.

Usage:  python src/03_analysis.py

Outputs
  reports/tables/*.csv     result of every query in sql/analysis/
  reports/figures/*.png    charts
  reports/findings.md      headline numbers and insights (generated from the data)
"""
import sqlite3
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from config import DB_PATH, FIG_DIR, REPORTS_DIR, SQL_DIR, TABLE_DIR  # noqa: E402

# Validated reference palette (dataviz skill): one primary hue + a one-hue sequential ramp.
BLUE = "#257de0"
GREY = "#9c9c9c"
TEXT = "#191919"
TEXT_2 = "#666666"
SEQ_BLUES = LinearSegmentedColormap.from_list(
    "seq_blue", ["#f4f8fd", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#d0d0d0",
    "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#ececec", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": TEXT,
    "axes.titlelocation": "left", "figure.dpi": 110, "savefig.dpi": 150,
    "savefig.bbox": "tight",
})

brl = FuncFormatter(lambda v, _: f"R${v / 1e6:.1f}M" if v >= 1e6 else ("R$0" if v == 0 else f"R${v / 1e3:.0f}K"))


def run_queries(con) -> dict[str, pd.DataFrame]:
    results = {}
    for path in sorted((SQL_DIR / "analysis").glob("*.sql")):
        name = path.stem.split("_", 1)[1]
        df = pd.read_sql(path.read_text(), con)
        df.to_csv(TABLE_DIR / f"{name}.csv", index=False)
        results[name] = df
        print(f"  {path.name:34s} -> {len(df):>6,} rows")
    return results


def save(fig, name):
    fig.savefig(FIG_DIR / f"{name}.png")
    plt.close(fig)


def chart_monthly(df):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    x = pd.to_datetime(df.year_month)
    ax.plot(x, df.revenue, color=BLUE, lw=2, marker="o", ms=4)
    ax.yaxis.set_major_formatter(brl)
    peak = df.loc[df.revenue.idxmax()]
    ax.annotate(f"Black Friday {peak.year_month}\nR${peak.revenue / 1e6:.2f}M",
                xy=(pd.to_datetime(peak.year_month), peak.revenue), xytext=(-110, -8),
                textcoords="offset points", color=TEXT, fontsize=9,
                arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_title("Monthly revenue (items + freight), Jan 2017 to Aug 2018")
    ax.set_ylim(0, df.revenue.max() * 1.15)
    save(fig, "01_monthly_revenue")


def chart_categories(df):
    top = df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(top.category, top.revenue, color=BLUE, height=0.7)
    ax.xaxis.set_major_formatter(brl)
    ax.grid(axis="y", visible=False)
    for y, (v, s) in enumerate(zip(top.revenue, top.revenue_share_pct)):
        ax.text(v, y, f"  {s:.1f}%", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_title("Top 15 categories by product revenue (share of total)")
    save(fig, "02_top_categories")


def chart_delivery(df):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    labels = df.delivery_bucket.str.slice(3)
    colors = [BLUE if "early" in b else "#ec4647" for b in df.delivery_bucket]
    ax.bar(labels, df.avg_review, color=colors, width=0.65)
    for i, (v, n) in enumerate(zip(df.avg_review, df.orders)):
        ax.text(i, v + 0.06, f"{v:.2f}", ha="center", fontsize=9, color=TEXT)
        ax.text(i, 0.12, f"{n:,} orders", ha="center", fontsize=7.5, color="white")
    ax.set_ylim(0, 5)
    ax.set_ylabel("Average review score (1-5)")
    ax.grid(axis="x", visible=False)
    ax.set_title("Late deliveries wreck review scores (blue = early/on time, red = late)")
    save(fig, "03_delivery_vs_reviews")


def chart_heatmap(matrix: pd.DataFrame, title, name, fmt, xlabel, ylabel, figsize):
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(matrix.values, cmap=SEQ_BLUES, aspect="auto")
    ax.set_xticks(range(matrix.shape[1]), matrix.columns)
    ax.set_yticks(range(matrix.shape[0]), matrix.index)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    if fmt:
        vmax = np.nanmax(matrix.values)
        for (r, c), v in np.ndenumerate(matrix.values):
            if not np.isnan(v):
                ax.text(c, r, fmt(v), ha="center", va="center", fontsize=7,
                        color="white" if v > vmax * 0.55 else TEXT)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    fig.colorbar(im, ax=ax, shrink=0.8)
    save(fig, name)


def chart_rfm(rfm):
    seg = rfm.groupby("segment").agg(customers=("customer_unique_id", "count"),
                                     revenue=("monetary", "sum")).sort_values("revenue")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.barh(seg.index, seg.revenue, color=BLUE, height=0.65)
    ax.xaxis.set_major_formatter(brl)
    ax.grid(axis="y", visible=False)
    for y, (v, n) in enumerate(zip(seg.revenue, seg.customers)):
        ax.text(v, y, f"  {n:,} customers", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_title("RFM segments: lifetime revenue and customer count")
    save(fig, "06_rfm_segments")
    return seg


def chart_states(df):
    top = df.sort_values("orders", ascending=False).head(15).sort_values("avg_delivery_days")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(top.state_name, top.avg_delivery_days, color=BLUE, height=0.7)
    for y, (v, late) in enumerate(zip(top.avg_delivery_days, top.late_rate_pct)):
        ax.text(v, y, f"  {v:.1f} d, {late:.0f}% late", va="center", fontsize=8.5, color=TEXT_2)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average days from purchase to delivery")
    ax.set_title("Delivery time by customer state (15 largest states)")
    ax.set_xlim(0, top.avg_delivery_days.max() * 1.3)
    save(fig, "07_delivery_by_state")


def main() -> int:
    for d in (FIG_DIR, TABLE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    print("Running SQL analysis queries")
    r = run_queries(con)

    # ---------------- headline KPIs (SQL on the fact table)
    k = pd.read_sql("""
        SELECT COUNT(*) AS orders, SUM(order_value) AS revenue, AVG(order_value) AS aov,
               COUNT(DISTINCT customer_unique_id) AS customers,
               AVG(CASE WHEN is_delivered = 1 THEN delivery_days END) AS avg_delivery_days,
               100.0 * SUM(delivery_status = 'Late') / SUM(is_delivered) AS late_rate,
               AVG(review_score) AS avg_review,
               100.0 * SUM(freight_value) / SUM(order_value) AS freight_share
        FROM fact_orders WHERE is_revenue_order = 1""", con).iloc[0]
    con.close()

    # ---------------- Python-side analysis
    m = r["monthly_kpis"]
    y17 = m[m.year_month.between("2017-01", "2017-08")].revenue.sum()
    y18 = m[m.year_month.between("2018-01", "2018-08")].revenue.sum()
    yoy = 100 * (y18 / y17 - 1)

    cat = r["category_pareto"]
    n80 = int((cat.cumulative_share_pct < 80).sum() + 1)

    dv = r["delivery_vs_reviews"]
    on_time = dv[dv.delivery_bucket.str.contains("early")]
    late = dv[dv.delivery_bucket.str.contains("late")]
    review_on_time = np.average(on_time.avg_review, weights=on_time.orders)
    review_late = np.average(late.avg_review, weights=late.orders)

    coh = r["cohort_retention"]
    coh_m = coh[coh.month_number.between(1, 12)].pivot(index="cohort_month", columns="month_number",
                                                        values="retention_pct")
    # Months with no repeat buyers are 0%; months not yet elapsed (data ends Aug 2018) stay blank.
    coh_m = coh_m.reindex(columns=range(1, 13)).fillna(0.0)
    last = pd.Period("2018-08", "M")
    for cm in coh_m.index:
        age = (last - pd.Period(cm, "M")).n
        coh_m.loc[cm, [c for c in coh_m.columns if c > age]] = np.nan
    coh_m = coh_m.dropna(how="all")
    month1_ret = coh[coh.month_number == 1].retention_pct.mean()
    any_repeat = r["repeat_customers"].set_index("customer_type")

    wh = r["weekday_hour_heatmap"]
    wh_m = wh.pivot(index="day_name", columns="hour_of_day", values="orders")
    wh_m = wh_m.reindex(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]).fillna(0)
    peak_hours = wh.groupby("hour_of_day").orders.sum().nlargest(3).index.tolist()

    st = r["state_performance"]
    pay = r["payment_mix"]
    sel = r["seller_scorecard"]

    # ---------------- charts
    print("Drawing charts")
    chart_monthly(m)
    chart_categories(cat)
    chart_delivery(dv)
    chart_heatmap(coh_m, "Cohort retention: % of customers buying again N months after first order",
                  "04_cohort_retention", lambda v: f"{v:.1f}", "Months since first order",
                  "Cohort (first purchase month)", (11, 7))
    chart_heatmap(wh_m, "Orders by weekday and hour of day", "05_orders_weekday_hour", None,
                  "Hour of day", "", (11, 3.6))
    seg = chart_rfm(r["rfm_segments"])
    chart_states(st)

    # ---------------- findings
    sp = st.set_index("state").loc["SP"]
    worst = st[st.orders >= 1000].sort_values("late_rate_pct", ascending=False).iloc[0]
    top_seg = seg.sort_values("revenue", ascending=False)
    md = f"""# Findings: Olist e-commerce, 2016-2018

Generated by `src/03_analysis.py` from the SQLite star schema. All money in Brazilian reais (BRL).
Revenue = item price + freight on orders that were not canceled or unavailable.

## Headline KPIs

| KPI | Value |
|---|---|
| Revenue | R${k.revenue / 1e6:,.2f}M |
| Orders | {k.orders:,.0f} |
| Customers | {k.customers:,.0f} |
| Average order value | R${k.aov:,.2f} |
| Average delivery time | {k.avg_delivery_days:.1f} days |
| Late delivery rate | {k.late_rate:.1f}% |
| Average review score | {k.avg_review:.2f} / 5 |
| Freight as % of order value | {k.freight_share:.1f}% |

## Insights

1. **The business grew fast.** Revenue for Jan to Aug 2018 was R${y18 / 1e6:.2f}M, up {yoy:.0f}% on
   the same months of 2017. The single biggest month was {m.loc[m.revenue.idxmax(), 'year_month']}
   (Black Friday) at R${m.revenue.max() / 1e6:.2f}M. Growth flattened from early 2018, with monthly
   revenue holding around R${m[m.year_month >= '2018-01'].revenue.mean() / 1e6:.2f}M.
2. **Revenue is spread across many categories.** The top category ({cat.category.iloc[0]}) is only
   {cat.revenue_share_pct.iloc[0]:.1f}% of product revenue, and it takes {n80} of {len(cat)} categories to
   reach 80%.
3. **Late delivery is the main driver of bad reviews.** Orders delivered on or before the promised
   date average {review_on_time:.2f} stars; late orders average {review_late:.2f}. At 8+ days late,
   {late.pct_negative_reviews.iloc[-1]:.0f}% of reviews are 1 or 2 stars. Being early barely moves the
   score, so the damage is concentrated in the {late.orders.sum() / dv.orders.sum() * 100:.1f}% of orders that arrive late.
4. **Delivery promises are padded.** {on_time[on_time.delivery_bucket.str.contains('10')].orders.sum() / dv.orders.sum() * 100:.0f}%
   of delivered orders arrive 10+ days before the estimated date, which suggests the promised dates
   are conservative and could be tightened to improve conversion.
5. **Geography matters.** São Paulo is {sp.revenue / st.revenue.sum() * 100:.0f}% of revenue with
   {sp.avg_delivery_days:.1f}-day average delivery. Among states with 1,000+ orders, {worst.state_name}
   has the worst late rate at {worst.late_rate_pct:.1f}% and an average review of {worst.avg_review:.2f}.
6. **Almost nobody comes back.** Only {any_repeat.loc['Repeat', 'pct_customers']:.1f}% of customers
   ever placed a second order, and average month-1 retention across cohorts is {month1_ret:.2f}%.
   Repeat customers are worth R${any_repeat.loc['Repeat', 'avg_lifetime_value']:.0f} each versus
   R${any_repeat.loc['One-time', 'avg_lifetime_value']:.0f} for one-time buyers, so retention is the
   clearest growth lever.
7. **Seller revenue is concentrated.** The top quarter of sellers generate
   {sel.revenue_share_pct.iloc[0]:.0f}% of revenue; the bottom quarter only {sel.revenue_share_pct.iloc[-1]:.1f}%.
8. **Customers pay by card, in instalments.** Credit card is {pay.share_of_value_pct.iloc[0]:.0f}% of
   value with an average of {pay.avg_installments.iloc[0]:.1f} instalments; boleto (bank slip) is
   {pay[pay.payment_type.str.startswith('Boleto')].share_of_value_pct.iloc[0]:.0f}%.
9. **Shopping runs from mid-morning to late evening** (10:00 to 22:00). The single busiest hours are {', '.join(f'{h}:00' for h in sorted(peak_hours))},
   and Monday to Wednesday are the busiest days, with weekends the quietest.
10. **RFM:** the largest revenue segment is "{top_seg.index[0]}" (R${top_seg.revenue.iloc[0] / 1e6:.2f}M
   from {top_seg.customers.iloc[0]:,} customers). Only {seg.loc['Champions', 'customers']:,} customers are
   recent repeat buyers ("Champions").

## Recommendations

- Prioritise logistics in the Northeast (Alagoas, Maranhão, Ceará, Bahia) and in Rio de Janeiro,
  where late rates are highest; a late order averages roughly {review_on_time - review_late:.1f} fewer review stars than an on-time one.
- Tighten estimated delivery dates where the network reliably beats them.
- Launch a second-purchase programme (post-delivery voucher, category cross-sell) aimed at the
  "New high-value" and "At risk - high value" RFM segments.
- Plan capacity and marketing around Black Friday: November 2017 revenue was
  {(m.revenue.max() / m.set_index('year_month').loc['2017-10', 'revenue'] - 1) * 100:.0f}% above October.

## Charts

![Monthly revenue](figures/01_monthly_revenue.png)
![Top categories](figures/02_top_categories.png)
![Delivery vs reviews](figures/03_delivery_vs_reviews.png)
![Cohort retention](figures/04_cohort_retention.png)
![Orders by weekday and hour](figures/05_orders_weekday_hour.png)
![RFM segments](figures/06_rfm_segments.png)
![Delivery by state](figures/07_delivery_by_state.png)
"""
    (REPORTS_DIR / "findings.md").write_text(md)
    print(f"Findings written to {REPORTS_DIR / 'findings.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
