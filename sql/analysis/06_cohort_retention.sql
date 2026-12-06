-- Monthly acquisition cohorts: % of each cohort that ordered again N months later.
WITH orders AS (
    SELECT o.customer_unique_id,
           c.cohort_month,
           (CAST(strftime('%Y', o.purchase_ts) AS INTEGER) - CAST(substr(c.cohort_month, 1, 4) AS INTEGER)) * 12
         + (CAST(strftime('%m', o.purchase_ts) AS INTEGER) - CAST(substr(c.cohort_month, 6, 2) AS INTEGER))
               AS month_number
    FROM fact_orders o
    JOIN dim_customer c ON c.customer_unique_id = o.customer_unique_id
    WHERE o.is_revenue_order = 1
),
cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT customer_unique_id) AS customers
    FROM orders WHERE month_number = 0 GROUP BY cohort_month
)
SELECT o.cohort_month,
       s.customers                                                     AS cohort_customers,
       o.month_number,
       COUNT(DISTINCT o.customer_unique_id)                            AS active_customers,
       ROUND(100.0 * COUNT(DISTINCT o.customer_unique_id) / s.customers, 2) AS retention_pct
FROM orders o
JOIN cohort_size s ON s.cohort_month = o.cohort_month
WHERE o.cohort_month BETWEEN '2017-01' AND '2018-08'
GROUP BY o.cohort_month, s.customers, o.month_number
ORDER BY o.cohort_month, o.month_number;
