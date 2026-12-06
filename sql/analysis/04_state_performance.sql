-- Revenue and logistics performance by customer state.
SELECT c.state,
       c.state_name,
       c.region,
       COUNT(*)                                                         AS orders,
       ROUND(SUM(o.order_value), 2)                                     AS revenue,
       ROUND(AVG(o.order_value), 2)                                     AS avg_order_value,
       ROUND(100.0 * SUM(o.freight_value) / SUM(o.order_value), 1)      AS freight_pct_of_value,
       ROUND(AVG(CASE WHEN o.is_delivered = 1 THEN o.delivery_days END), 1) AS avg_delivery_days,
       ROUND(100.0 * SUM(CASE WHEN o.delivery_status = 'Late' THEN 1 ELSE 0 END)
             / NULLIF(SUM(o.is_delivered), 0), 1)                       AS late_rate_pct,
       ROUND(AVG(o.review_score), 2)                                    AS avg_review
FROM fact_orders o
JOIN dim_customer c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_revenue_order = 1
GROUP BY c.state, c.state_name, c.region
ORDER BY revenue DESC;
