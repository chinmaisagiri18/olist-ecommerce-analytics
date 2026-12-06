-- Post-load data quality checks. Every query should return 0 in the "failures" column.
SELECT 'orders without customer'        AS check_name, COUNT(*) AS failures
FROM fact_orders o LEFT JOIN dim_customer c USING (customer_unique_id) WHERE c.customer_unique_id IS NULL
UNION ALL
SELECT 'items without product',        COUNT(*) FROM fact_order_items i LEFT JOIN dim_product p USING (product_id) WHERE p.product_id IS NULL
UNION ALL
SELECT 'items without seller',         COUNT(*) FROM fact_order_items i LEFT JOIN dim_seller s USING (seller_id) WHERE s.seller_id IS NULL
UNION ALL
SELECT 'orders outside date dim',      COUNT(*) FROM fact_orders o LEFT JOIN dim_date d ON d.date_key = o.purchase_date_key WHERE d.date_key IS NULL
UNION ALL
SELECT 'duplicate reviews per order',  COUNT(*) - COUNT(DISTINCT order_id) FROM fact_reviews
UNION ALL
SELECT 'negative prices',              COUNT(*) FROM fact_order_items WHERE price < 0 OR freight_value < 0
UNION ALL
SELECT 'order value != item sum',      COUNT(*) FROM fact_orders o
       JOIN (SELECT order_id, SUM(price + freight_value) v FROM fact_order_items GROUP BY order_id) i USING (order_id)
       WHERE ABS(o.order_value - i.v) > 0.01
UNION ALL
SELECT 'revenue orders with no items', COUNT(*) FROM fact_orders WHERE is_revenue_order = 1 AND item_count = 0
UNION ALL
SELECT 'delivered before purchase',    COUNT(*) FROM fact_orders WHERE delivery_days < 0;
