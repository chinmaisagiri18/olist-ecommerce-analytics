-- Monthly revenue, orders, AOV and month-over-month growth (window: LAG).
WITH monthly AS (
    SELECT d.year_month,
           COUNT(*)                                AS orders,
           COUNT(DISTINCT o.customer_unique_id)    AS customers,
           ROUND(SUM(o.order_value), 2)            AS revenue,
           ROUND(SUM(o.items_value), 2)            AS product_revenue,
           ROUND(SUM(o.freight_value), 2)          AS freight_revenue
    FROM fact_orders o
    JOIN dim_date d ON d.date_key = o.purchase_date_key
    WHERE o.is_revenue_order = 1
      AND d.full_date BETWEEN '2017-01-01' AND '2018-08-31'
    GROUP BY d.year_month
)
SELECT year_month,
       orders,
       customers,
       revenue,
       product_revenue,
       freight_revenue,
       ROUND(revenue / orders, 2)                                              AS avg_order_value,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year_month))
             / LAG(revenue) OVER (ORDER BY year_month), 1)                     AS revenue_mom_pct,
       ROUND(AVG(revenue) OVER (ORDER BY year_month
             ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2)                 AS revenue_3m_avg
FROM monthly
ORDER BY year_month;
