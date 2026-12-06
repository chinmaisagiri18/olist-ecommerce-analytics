-- How delivery delay drives customer satisfaction.
SELECT CASE
         WHEN delay_days <= -10 THEN '1. 10+ days early'
         WHEN delay_days <= -5  THEN '2. 5-9 days early'
         WHEN delay_days <= 0   THEN '3. 0-4 days early'
         WHEN delay_days <= 3   THEN '4. 1-3 days late'
         WHEN delay_days <= 7   THEN '5. 4-7 days late'
         ELSE                        '6. 8+ days late'
       END                                                         AS delivery_bucket,
       COUNT(*)                                                    AS orders,
       ROUND(AVG(review_score), 2)                                 AS avg_review,
       ROUND(100.0 * AVG(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0 END), 1) AS pct_negative_reviews,
       ROUND(100.0 * AVG(CASE WHEN review_score = 5 THEN 1.0 ELSE 0 END), 1)  AS pct_five_star
FROM fact_orders
WHERE is_delivered = 1 AND review_score IS NOT NULL
GROUP BY delivery_bucket
ORDER BY delivery_bucket;
