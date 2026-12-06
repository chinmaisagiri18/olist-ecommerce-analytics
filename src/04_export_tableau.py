"""Step 4: build the Tableau reporting views and export them as CSVs.

Usage:  python src/04_export_tableau.py

Writes data/tableau/orders.csv and data/tableau/order_items.csv
(UTF-8, ISO dates). Open them in Tableau Public as described in tableau/README.md.
"""
import sqlite3
import sys

import pandas as pd

from config import DB_PATH, SQL_DIR, TABLEAU_DIR

OUT_DIR = TABLEAU_DIR
EXPORTS = {"orders": "vw_tableau_orders", "order_items": "vw_tableau_order_items"}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)

    # Materialise RFM segments so the orders view can join them.
    rfm = pd.read_sql((SQL_DIR / "analysis" / "07_rfm_segments.sql").read_text(), con)
    rfm.to_sql("customer_rfm", con, if_exists="replace", index=False)
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_rfm_customer ON customer_rfm (customer_unique_id)")
    con.executescript((SQL_DIR / "03_tableau_views.sql").read_text())

    for name, view in EXPORTS.items():
        df = pd.read_sql(f"SELECT * FROM {view}", con)
        # whole-number columns that contain NULLs come back as float: keep them integers
        for col in df.columns:
            s = df[col]
            if s.dtype == "float64" and s.dropna().mod(1).eq(0).all() and col in {
                    "max_installments", "review_score", "customer_order_number", "months_since_first",
                    "rfm_recency_days"}:
                df[col] = s.astype("Int64")
        path = OUT_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"  {path.name:16s} {len(df):>8,} rows  {df.shape[1]} cols  {path.stat().st_size / 1e6:.0f} MB")
    con.commit()
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
