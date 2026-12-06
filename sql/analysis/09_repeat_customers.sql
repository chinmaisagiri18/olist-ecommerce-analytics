-- Repeat-purchase headline: share of customers and revenue from repeat buyers.
WITH cust AS (
    SELECT customer_unique_id, COUNT(*) AS orders, SUM(order_value) AS revenue
    FROM fact_orders WHERE is_revenue_order = 1
    GROUP BY customer_unique_id
)
SELECT CASE WHEN orders = 1 THEN 'One-time' ELSE 'Repeat' END AS customer_type,
       COUNT(*)                                                AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)      AS pct_customers,
       ROUND(SUM(revenue), 2)                                  AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS pct_revenue,
       ROUND(AVG(revenue), 2)                                  AS avg_lifetime_value
FROM cust
GROUP BY customer_type;
