-- Product categories ranked by revenue with cumulative share (Pareto / 80-20).
WITH cat AS (
    SELECT p.category,
           COUNT(DISTINCT i.order_id)          AS orders,
           COUNT(*)                            AS items_sold,
           ROUND(SUM(i.price), 2)              AS revenue,
           ROUND(AVG(i.price), 2)              AS avg_item_price,
           ROUND(AVG(o.review_score), 2)       AS avg_review
    FROM fact_order_items i
    JOIN dim_product p  ON p.product_id = i.product_id
    JOIN fact_orders o  ON o.order_id = i.order_id
    WHERE i.is_revenue_order = 1
    GROUP BY p.category
)
SELECT RANK() OVER (ORDER BY revenue DESC)                                   AS revenue_rank,
       category, orders, items_sold, revenue, avg_item_price, avg_review,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2)                     AS revenue_share_pct,
       ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC
             ROWS UNBOUNDED PRECEDING) / SUM(revenue) OVER (), 2)           AS cumulative_share_pct
FROM cat
ORDER BY revenue DESC;
