-- When do customers buy? Orders by weekday and hour of day.
SELECT d.day_of_week,
       d.day_name,
       CAST(strftime('%H', o.purchase_ts) AS INTEGER) AS hour_of_day,
       COUNT(*)                                       AS orders
FROM fact_orders o
JOIN dim_date d ON d.date_key = o.purchase_date_key
WHERE o.is_revenue_order = 1
GROUP BY d.day_of_week, d.day_name, hour_of_day
ORDER BY d.day_of_week, hour_of_day;
