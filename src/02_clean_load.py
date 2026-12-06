"""Step 2: clean the raw Olist CSVs, model them as a star schema and load SQLite.

Usage:  python src/02_clean_load.py

Outputs
  data/db/olist.db               SQLite database (schema from sql/01_schema.sql)
  reports/data_quality.md        what was found and what was done about it
"""
import sqlite3
import sys
import unicodedata

import numpy as np
import pandas as pd

from config import (BR_STATES, DB_PATH, EXTRA_CATEGORY_TRANSLATIONS, NON_REVENUE_STATUSES,
                    RAW_DIR, REPORTS_DIR, SQL_DIR)

DQ_LOG: list[str] = []


def log(msg: str) -> None:
    print("  " + msg)
    DQ_LOG.append(f"- {msg}")


def read(name: str, **kw) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / f"{name}.csv", encoding="utf-8-sig", **kw)
    print(f"read {name}: {len(df):,} rows")
    return df


def clean_text(s: pd.Series) -> pd.Series:
    """Trim, strip accents and title-case free-text place names."""
    def fix(v):
        if pd.isna(v):
            return v
        v = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode()
        return " ".join(v.split()).title()
    return s.map(fix)


def zip5(s: pd.Series) -> pd.Series:
    return s.astype(str).str.zfill(5)


def add_state_info(df: pd.DataFrame) -> pd.DataFrame:
    df["state"] = df["state"].str.upper().str.strip()
    df["state_name"] = df["state"].map(lambda x: BR_STATES.get(x, (None, None))[0])
    df["region"] = df["state"].map(lambda x: BR_STATES.get(x, (None, None))[1])
    return df


# ----------------------------------------------------------------- geolocation
def build_geo() -> pd.DataFrame:
    g = read("olist_geolocation_dataset", dtype={"geolocation_zip_code_prefix": str})
    before = len(g)
    g = g.drop_duplicates()
    log(f"Geolocation: dropped {before - len(g):,} exact duplicate rows.")
    in_brazil = g.geolocation_lat.between(-34, 5.5) & g.geolocation_lng.between(-74, -34)
    log(f"Geolocation: dropped {(~in_brazil).sum():,} points outside Brazil's bounding box.")
    g = g[in_brazil]
    geo = (g.groupby(zip5(g.geolocation_zip_code_prefix))[["geolocation_lat", "geolocation_lng"]]
             .median().rename(columns={"geolocation_lat": "latitude", "geolocation_lng": "longitude"}))
    geo.index.name = "zip_prefix"
    return geo.reset_index()


# ------------------------------------------------------------------- products
def build_products() -> pd.DataFrame:
    p = read("olist_products_dataset")
    t = read("product_category_name_translation")
    trans = dict(zip(t.product_category_name, t.product_category_name_english))
    trans.update(EXTRA_CATEGORY_TRANSLATIONS)
    missing = p.product_category_name.isna().sum()
    log(f"Products: {missing} products have no category; labelled 'Unknown'.")
    log(f"Products: added English names for {len(EXTRA_CATEGORY_TRANSLATIONS)} categories "
        "missing from Olist's translation file.")
    p["category_pt"] = p.product_category_name.fillna("desconhecido")
    p["category"] = (p.product_category_name.map(trans).fillna("unknown")
                     .str.replace("_", " ").str.title())
    p = p.rename(columns={"product_weight_g": "weight_g", "product_length_cm": "length_cm",
                          "product_height_cm": "height_cm", "product_width_cm": "width_cm",
                          "product_photos_qty": "photos_qty"})
    p["volume_cm3"] = p.length_cm * p.height_cm * p.width_cm
    p["weight_band"] = pd.cut(p.weight_g, [-np.inf, 500, 2000, 10000, np.inf],
                              labels=["< 0.5 kg", "0.5-2 kg", "2-10 kg", "> 10 kg"]).astype(str)
    p.loc[p.weight_g.isna(), "weight_band"] = "Unknown"
    p["photos_qty"] = p.photos_qty.astype("Int64")
    return p[["product_id", "category_pt", "category", "weight_g", "length_cm", "height_cm",
              "width_cm", "volume_cm3", "photos_qty", "weight_band"]]


# -------------------------------------------------------------------- sellers
def build_sellers(geo: pd.DataFrame) -> pd.DataFrame:
    s = read("olist_sellers_dataset", dtype={"seller_zip_code_prefix": str})
    s = s.rename(columns={"seller_zip_code_prefix": "zip_prefix", "seller_city": "city",
                          "seller_state": "state"})
    s["zip_prefix"] = zip5(s.zip_prefix)
    s["city"] = clean_text(s.city)
    s = add_state_info(s).merge(geo, on="zip_prefix", how="left")
    log(f"Sellers: {s.latitude.isna().sum()} sellers have no coordinates for their zip prefix.")
    return s[["seller_id", "zip_prefix", "city", "state", "state_name", "region", "latitude", "longitude"]]


# --------------------------------------------------------------------- orders
TS_COLS = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
           "order_delivered_customer_date", "order_estimated_delivery_date"]


def build_orders_base() -> pd.DataFrame:
    o = read("olist_orders_dataset", parse_dates=TS_COLS)
    o = o.rename(columns={"order_purchase_timestamp": "purchase_ts", "order_approved_at": "approved_ts",
                          "order_delivered_carrier_date": "delivered_carrier_ts",
                          "order_delivered_customer_date": "delivered_customer_ts",
                          "order_estimated_delivery_date": "estimated_delivery_date"})
    bad = o.delivered_customer_ts < o.purchase_ts
    log(f"Orders: {bad.sum()} orders delivered before purchase; delivery date set to null.")
    o.loc[bad, "delivered_customer_ts"] = pd.NaT
    inconsistent = (o.order_status == "delivered") & o.delivered_customer_ts.isna()
    log(f"Orders: {inconsistent.sum()} orders are 'delivered' with no delivery date; "
        "kept as revenue but excluded from delivery-time metrics.")
    return o


def build_reviews(order_ids: set) -> pd.DataFrame:
    r = read("olist_order_reviews_dataset",
             parse_dates=["review_creation_date", "review_answer_timestamp"])
    r = r[r.order_id.isin(order_ids)]
    n_before = len(r)
    r = (r.sort_values("review_answer_timestamp")
          .drop_duplicates("order_id", keep="last"))
    log(f"Reviews: {n_before - len(r):,} extra reviews on orders with several reviews removed "
        "(latest answered review kept).")
    r["has_comment"] = (r.review_comment_message.notna() | r.review_comment_title.notna()).astype(int)
    r["response_hours"] = ((r.review_answer_timestamp - r.review_creation_date)
                           .dt.total_seconds() / 3600).round(1)
    return r.rename(columns={"review_creation_date": "review_created_date",
                             "review_answer_timestamp": "review_answered_ts"})[
        ["order_id", "review_id", "review_score", "has_comment", "review_created_date",
         "review_answered_ts", "response_hours"]]


def build_payments() -> pd.DataFrame:
    pay = read("olist_order_payments_dataset")
    n_nd = (pay.payment_type == "not_defined").sum()
    log(f"Payments: {n_nd} payments with type 'not_defined' relabelled 'Unknown'.")
    pay["payment_type"] = (pay.payment_type.replace({"not_defined": "unknown", "boleto": "boleto (bank slip)"})
                           .str.replace("_", " ").str.capitalize())
    pay = pay.rename(columns={"payment_installments": "installments"})
    zero_inst = pay.installments < 1
    log(f"Payments: {zero_inst.sum()} payments with 0 installments set to 1.")
    pay.loc[zero_inst, "installments"] = 1
    return pay


def days(a: pd.Series, b: pd.Series) -> pd.Series:
    return ((a - b).dt.total_seconds() / 86400).round(2)


def main() -> int:
    geo = build_geo()
    products = build_products()
    sellers = build_sellers(geo)
    orders = build_orders_base()
    items = read("olist_order_items_dataset", parse_dates=["shipping_limit_date"])
    payments = build_payments()
    reviews = build_reviews(set(orders.order_id))
    cust_raw = read("olist_customers_dataset", dtype={"customer_zip_code_prefix": str})

    # ---- order-level aggregates from items and payments
    item_agg = items.groupby("order_id").agg(item_count=("order_item_id", "count"),
                                             seller_count=("seller_id", "nunique"),
                                             items_value=("price", "sum"),
                                             freight_value=("freight_value", "sum"))
    pay_main = (payments.sort_values("payment_value", ascending=False)
                .drop_duplicates("order_id").set_index("order_id")["payment_type"])
    pay_agg = payments.groupby("order_id").agg(payment_value=("payment_value", "sum"),
                                               max_installments=("installments", "max"))
    pay_agg["payment_type"] = pay_main

    o = (orders.merge(cust_raw[["customer_id", "customer_unique_id"]], on="customer_id", how="left")
               .merge(item_agg, on="order_id", how="left")
               .merge(pay_agg, on="order_id", how="left")
               .merge(reviews[["order_id", "review_score"]], on="order_id", how="left"))
    no_items = o.item_count.isna().sum()
    log(f"Orders: {no_items} orders have no item lines (almost all canceled/unavailable); values set to 0.")
    for c in ["item_count", "seller_count", "items_value", "freight_value"]:
        o[c] = o[c].fillna(0)
    o["order_value"] = (o.items_value + o.freight_value).round(2)
    o["is_revenue_order"] = ((~o.order_status.isin(NON_REVENUE_STATUSES)) & (o.item_count > 0)).astype(int)
    o["is_delivered"] = ((o.order_status == "delivered") & o.delivered_customer_ts.notna()).astype(int)
    o["approval_hours"] = (days(o.approved_ts, o.purchase_ts) * 24).round(1)
    o["delivery_days"] = days(o.delivered_customer_ts, o.purchase_ts)
    o["estimated_days"] = days(o.estimated_delivery_date, o.purchase_ts)
    o["delay_days"] = days(o.delivered_customer_ts.dt.normalize(), o.estimated_delivery_date)
    o["delivery_status"] = np.where(o.is_delivered == 0, "Not delivered",
                                    np.where(o.delay_days > 0, "Late", "On time"))
    o["purchase_date_key"] = o.purchase_ts.dt.strftime("%Y%m%d").astype(int)
    # nth purchase per customer, counting only orders that became sales
    o = o.sort_values(["customer_unique_id", "purchase_ts"])
    rev = o.is_revenue_order == 1
    o["customer_order_number"] = pd.NA
    o.loc[rev, "customer_order_number"] = o[rev].groupby("customer_unique_id").cumcount() + 1
    o["customer_order_number"] = o.customer_order_number.astype("Int64")

    # ---- customers: one row per real person, location from their latest order
    latest = (o.sort_values("purchase_ts").drop_duplicates("customer_unique_id", keep="last")
              [["customer_unique_id", "customer_id"]])
    c = latest.merge(cust_raw, on=["customer_unique_id", "customer_id"], how="left")
    c = c.rename(columns={"customer_zip_code_prefix": "zip_prefix", "customer_city": "city",
                          "customer_state": "state"})
    c["zip_prefix"] = zip5(c.zip_prefix)
    c["city"] = clean_text(c.city)
    c = add_state_info(c).merge(geo, on="zip_prefix", how="left")
    firsts = o[rev].groupby("customer_unique_id").agg(first_order_date=("purchase_ts", "min"),
                                                      total_orders=("order_id", "count"))
    c = c.merge(firsts, on="customer_unique_id", how="left")
    c["total_orders"] = c.total_orders.fillna(0).astype(int)
    c["cohort_month"] = c.first_order_date.dt.strftime("%Y-%m")
    c["first_order_date"] = c.first_order_date.dt.strftime("%Y-%m-%d")
    c["customer_type"] = np.select([c.total_orders > 1, c.total_orders == 1], ["Repeat", "One-time"],
                                   "No completed order")
    log(f"Customers: {len(cust_raw):,} per-order customer ids collapsed into {len(c):,} unique customers.")
    customers = c[["customer_unique_id", "zip_prefix", "city", "state", "state_name", "region",
                   "latitude", "longitude", "first_order_date", "cohort_month", "total_orders",
                   "customer_type"]]

    # ---- date dimension covering every order date
    d = pd.DataFrame({"full_date": pd.date_range(o.purchase_ts.min().normalize().replace(month=1, day=1),
                                                 "2018-12-31", freq="D")})
    dim_date = pd.DataFrame({
        "date_key": d.full_date.dt.strftime("%Y%m%d").astype(int),
        "full_date": d.full_date.dt.strftime("%Y-%m-%d"),
        "year": d.full_date.dt.year, "quarter": d.full_date.dt.quarter,
        "month": d.full_date.dt.month, "month_name": d.full_date.dt.strftime("%b"),
        "year_month": d.full_date.dt.strftime("%Y-%m"),
        "month_start": d.full_date.dt.to_period("M").dt.start_time.dt.strftime("%Y-%m-%d"),
        "week_of_year": d.full_date.dt.isocalendar().week.astype(int).values,
        "day_of_week": d.full_date.dt.dayofweek + 1, "day_name": d.full_date.dt.strftime("%a"),
        "is_weekend": (d.full_date.dt.dayofweek >= 5).astype(int),
    })

    # ---- item fact
    items = items.merge(o[["order_id", "purchase_date_key", "is_revenue_order"]], on="order_id")
    fact_items = items.rename(columns={"shipping_limit_date": "shipping_limit_ts"})[
        ["order_id", "order_item_id", "product_id", "seller_id", "purchase_date_key",
         "shipping_limit_ts", "price", "freight_value", "is_revenue_order"]]

    fact_orders = o[["order_id", "customer_id", "customer_unique_id", "order_status", "purchase_ts",
                     "purchase_date_key", "approved_ts", "delivered_carrier_ts", "delivered_customer_ts",
                     "estimated_delivery_date", "is_revenue_order", "is_delivered", "item_count",
                     "seller_count", "items_value", "freight_value", "order_value", "payment_value",
                     "payment_type", "max_installments", "review_score", "approval_hours",
                     "delivery_days", "estimated_days", "delay_days", "delivery_status",
                     "customer_order_number"]].copy()
    payments = payments[payments.order_id.isin(set(fact_orders.order_id))]
    fact_payments = payments[["order_id", "payment_sequential", "payment_type", "installments", "payment_value"]]

    # timestamps -> ISO text for SQLite
    def iso(df):
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
        return df

    tables = {
        "dim_date": dim_date, "dim_customer": customers, "dim_seller": sellers, "dim_product": products,
        "fact_orders": iso(fact_orders), "fact_order_items": iso(fact_items),
        "fact_payments": fact_payments, "fact_reviews": iso(reviews.copy()),
    }

    # ---- load
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.executescript((SQL_DIR / "01_schema.sql").read_text())
    for name, df in tables.items():
        df.to_sql(name, con, if_exists="append", index=False, chunksize=10_000)
        print(f"loaded {name}: {len(df):,} rows")
    fk_errors = con.execute("PRAGMA foreign_key_check").fetchall()
    con.close()
    if fk_errors:
        print(f"FOREIGN KEY VIOLATIONS: {len(fk_errors)}", fk_errors[:5])
        return 1

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = "\n".join(f"| {k} | {len(v):,} |" for k, v in tables.items())
    (REPORTS_DIR / "data_quality.md").write_text(
        "# Data quality log\n\nGenerated by `src/02_clean_load.py`.\n\n## Issues found and fixes applied\n\n"
        + "\n".join(DQ_LOG)
        + "\n\n## Loaded tables\n\n| Table | Rows |\n|---|---|\n" + rows
        + "\n\nForeign-key check: passed (0 violations).\n")
    print(f"Database written to {DB_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
