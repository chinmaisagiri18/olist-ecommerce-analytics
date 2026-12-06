-- Seller scorecard: revenue quartile (NTILE) vs. service quality.
WITH seller AS (
    SELECT i.seller_id,
           s.state                                                      AS seller_state,
           COUNT(DISTINCT i.order_id)                                   AS orders,
           ROUND(SUM(i.price), 2)                                       AS revenue,
           ROUND(AVG(o.review_score), 2)                                AS avg_review,
           ROUND(100.0 * AVG(CASE WHEN o.delivery_status = 'Late' THEN 1.0 ELSE 0 END), 1) AS late_rate_pct
    FROM fact_order_items i
    JOIN fact_orders o ON o.order_id = i.order_id
    JOIN dim_seller  s ON s.seller_id = i.seller_id
    WHERE i.is_revenue_order = 1
    GROUP BY i.seller_id, s.state
),
ranked AS (
    SELECT *, NTILE(4) OVER (ORDER BY revenue DESC) AS revenue_quartile
    FROM seller
)
SELECT revenue_quartile,
       COUNT(*)                                 AS sellers,
       SUM(orders)                              AS orders,
       ROUND(SUM(revenue), 2)                   AS revenue,
       ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM seller), 1) AS revenue_share_pct,
       ROUND(AVG(avg_review), 2)                AS avg_review,
       ROUND(AVG(late_rate_pct), 1)             AS avg_late_rate_pct
FROM ranked
GROUP BY revenue_quartile
ORDER BY revenue_quartile;
