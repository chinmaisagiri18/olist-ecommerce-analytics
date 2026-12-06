-- =====================================================================
-- Olist e-commerce analytics: star schema
-- Dialect: SQLite 3.25+ (window functions). Types are kept generic so the
-- DDL ports to PostgreSQL / SQL Server with minimal changes
-- (TEXT -> VARCHAR, REAL -> DECIMAL/FLOAT, timestamps stored as ISO text).
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_reviews;
DROP TABLE IF EXISTS fact_payments;
DROP TABLE IF EXISTS fact_order_items;
DROP TABLE IF EXISTS fact_orders;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_seller;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;

-- ---------------------------------------------------------------- dims
CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,      -- YYYYMMDD
    full_date       TEXT    NOT NULL UNIQUE,  -- YYYY-MM-DD
    year            INTEGER NOT NULL,
    quarter         INTEGER NOT NULL,
    month           INTEGER NOT NULL,
    month_name      TEXT    NOT NULL,
    year_month      TEXT    NOT NULL,         -- YYYY-MM
    month_start     TEXT    NOT NULL,
    week_of_year    INTEGER NOT NULL,
    day_of_week     INTEGER NOT NULL,         -- 1 = Monday
    day_name        TEXT    NOT NULL,
    is_weekend      INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_customer (
    customer_unique_id  TEXT PRIMARY KEY,     -- the real person (customer_id is per order)
    zip_prefix          TEXT,
    city                TEXT,
    state               TEXT,
    state_name          TEXT,
    region              TEXT,
    latitude            REAL,
    longitude           REAL,
    first_order_date    TEXT,                 -- first completed (non-canceled) order
    cohort_month        TEXT,                 -- YYYY-MM of first completed order
    total_orders        INTEGER NOT NULL,     -- completed orders only
    customer_type       TEXT CHECK (customer_type IN ('One-time', 'Repeat', 'No completed order'))
);

CREATE TABLE dim_seller (
    seller_id   TEXT PRIMARY KEY,
    zip_prefix  TEXT,
    city        TEXT,
    state       TEXT,
    state_name  TEXT,
    region      TEXT,
    latitude    REAL,
    longitude   REAL
);

CREATE TABLE dim_product (
    product_id          TEXT PRIMARY KEY,
    category_pt         TEXT NOT NULL,
    category            TEXT NOT NULL,        -- English, title case
    weight_g            REAL,
    length_cm           REAL,
    height_cm           REAL,
    width_cm            REAL,
    volume_cm3          REAL,
    photos_qty          INTEGER,
    weight_band         TEXT
);

-- --------------------------------------------------------------- facts
-- Grain: one row per order.
CREATE TABLE fact_orders (
    order_id                TEXT PRIMARY KEY,
    customer_id             TEXT NOT NULL,
    customer_unique_id      TEXT NOT NULL REFERENCES dim_customer (customer_unique_id),
    order_status            TEXT NOT NULL,
    purchase_ts             TEXT NOT NULL,
    purchase_date_key       INTEGER NOT NULL REFERENCES dim_date (date_key),
    approved_ts             TEXT,
    delivered_carrier_ts    TEXT,
    delivered_customer_ts   TEXT,
    estimated_delivery_date TEXT,
    is_revenue_order        INTEGER NOT NULL CHECK (is_revenue_order IN (0, 1)),
    is_delivered            INTEGER NOT NULL CHECK (is_delivered IN (0, 1)),
    item_count              INTEGER NOT NULL,
    seller_count            INTEGER NOT NULL,
    items_value             REAL NOT NULL,    -- sum of item prices (BRL)
    freight_value           REAL NOT NULL,
    order_value             REAL NOT NULL,    -- items + freight
    payment_value           REAL,
    payment_type            TEXT,             -- main method by value
    max_installments        INTEGER,
    review_score            INTEGER CHECK (review_score BETWEEN 1 AND 5),
    approval_hours          REAL,
    delivery_days           REAL,             -- purchase -> delivered to customer
    estimated_days          REAL,             -- purchase -> promised date
    delay_days              REAL,             -- delivered - promised (negative = early)
    delivery_status         TEXT CHECK (delivery_status IN ('On time', 'Late', 'Not delivered')),
    customer_order_number   INTEGER           -- 1 = first completed order; NULL if canceled
);

-- Grain: one row per item line within an order.
CREATE TABLE fact_order_items (
    order_id            TEXT    NOT NULL REFERENCES fact_orders (order_id),
    order_item_id       INTEGER NOT NULL,
    product_id          TEXT    NOT NULL REFERENCES dim_product (product_id),
    seller_id           TEXT    NOT NULL REFERENCES dim_seller (seller_id),
    purchase_date_key   INTEGER NOT NULL REFERENCES dim_date (date_key),
    shipping_limit_ts   TEXT,
    price               REAL    NOT NULL,
    freight_value       REAL    NOT NULL,
    is_revenue_order    INTEGER NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

-- Grain: one row per payment (an order can be split across methods).
CREATE TABLE fact_payments (
    order_id            TEXT    NOT NULL REFERENCES fact_orders (order_id),
    payment_sequential  INTEGER NOT NULL,
    payment_type        TEXT    NOT NULL,
    installments        INTEGER NOT NULL,
    payment_value       REAL    NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

-- Grain: one review per order (latest answered review kept).
CREATE TABLE fact_reviews (
    order_id            TEXT PRIMARY KEY REFERENCES fact_orders (order_id),
    review_id           TEXT NOT NULL,
    review_score        INTEGER NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    has_comment         INTEGER NOT NULL,
    review_created_date TEXT,
    review_answered_ts  TEXT,
    response_hours      REAL
);

-- ------------------------------------------------------------- indexes
CREATE INDEX ix_orders_customer ON fact_orders (customer_unique_id);
CREATE INDEX ix_orders_date     ON fact_orders (purchase_date_key);
CREATE INDEX ix_orders_status   ON fact_orders (order_status);
CREATE INDEX ix_items_product   ON fact_order_items (product_id);
CREATE INDEX ix_items_seller    ON fact_order_items (seller_id);
CREATE INDEX ix_items_date      ON fact_order_items (purchase_date_key);
CREATE INDEX ix_customer_state  ON dim_customer (state);
