-- =====================================================================
-- Reporting views that feed Tableau.
-- Two flat views related on order_id in Tableau:
--   vw_tableau_orders       one row per order, with customer, date and RFM attributes
--   vw_tableau_order_items  one row per item line, with product and seller attributes
-- Requires table customer_rfm (built by src/04_export_tableau.py from
-- sql/analysis/07_rfm_segments.sql).
-- =====================================================================
DROP VIEW IF EXISTS vw_tableau_orders;
DROP VIEW IF EXISTS vw_tableau_order_items;

CREATE VIEW vw_tableau_orders AS
SELECT o.order_id,
       o.customer_unique_id,
       o.order_status,
       o.purchase_ts,
       d.full_date                                   AS purchase_date,
       d.year_month                                  AS purchase_month,
       d.day_name                                    AS purchase_weekday,
       d.day_of_week                                 AS purchase_weekday_num,
       CAST(strftime('%H', o.purchase_ts) AS INTEGER) AS purchase_hour,
       o.is_revenue_order,
       o.is_delivered,
       o.item_count,
       o.items_value,
       o.freight_value,
       o.order_value,
       o.payment_type,
       o.max_installments,
       o.review_score,
       o.delivery_days,
       o.estimated_days,
       o.delay_days,
       o.delivery_status,
       CASE
         WHEN o.is_delivered = 0 OR o.delay_days IS NULL THEN 'Not delivered'
         WHEN o.delay_days <= -10 THEN '10+ days early'
         WHEN o.delay_days <= -5  THEN '5-9 days early'
         WHEN o.delay_days <= 0   THEN '0-4 days early'
         WHEN o.delay_days <= 3   THEN '1-3 days late'
         WHEN o.delay_days <= 7   THEN '4-7 days late'
         ELSE                          '8+ days late'
       END                                           AS delay_bucket,
       CASE
         WHEN o.is_delivered = 0 OR o.delay_days IS NULL THEN 7
         WHEN o.delay_days <= -10 THEN 1
         WHEN o.delay_days <= -5  THEN 2
         WHEN o.delay_days <= 0   THEN 3
         WHEN o.delay_days <= 3   THEN 4
         WHEN o.delay_days <= 7   THEN 5
         ELSE                          6
       END                                           AS delay_bucket_order,
       o.customer_order_number,
       'Brazil'                                      AS customer_country,
       c.city                                        AS customer_city,
       c.state                                       AS customer_state,
       c.state_name                                  AS customer_state_name,
       c.region                                      AS customer_region,
       c.latitude                                    AS customer_lat,
       c.longitude                                   AS customer_lng,
       c.first_order_date,
       c.cohort_month,
       CASE WHEN o.is_revenue_order = 1 AND c.cohort_month IS NOT NULL THEN
         (CAST(strftime('%Y', o.purchase_ts) AS INTEGER) - CAST(substr(c.cohort_month, 1, 4) AS INTEGER)) * 12
       + (CAST(strftime('%m', o.purchase_ts) AS INTEGER) - CAST(substr(c.cohort_month, 6, 2) AS INTEGER))
       END                                           AS months_since_first,
       c.total_orders                                AS customer_total_orders,
       c.customer_type,
       COALESCE(r.segment, 'No completed order')     AS rfm_segment,
       r.recency_days                                AS rfm_recency_days,
       r.monetary                                    AS rfm_monetary
FROM fact_orders o
JOIN dim_date d          ON d.date_key = o.purchase_date_key
JOIN dim_customer c      ON c.customer_unique_id = o.customer_unique_id
LEFT JOIN customer_rfm r ON r.customer_unique_id = o.customer_unique_id;

CREATE VIEW vw_tableau_order_items AS
SELECT i.order_id,
       i.order_item_id,
       i.product_id,
       p.category                                    AS product_category,
       p.weight_band                                 AS product_weight_band,
       i.seller_id,
       s.city                                        AS seller_city,
       s.state                                       AS seller_state,
       s.region                                      AS seller_region,
       i.price,
       i.freight_value                               AS item_freight,
       i.is_revenue_order                            AS item_is_revenue
FROM fact_order_items i
JOIN dim_product p ON p.product_id = i.product_id
JOIN dim_seller  s ON s.seller_id = i.seller_id;
