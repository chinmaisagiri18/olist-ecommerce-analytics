-- RFM segmentation (Recency, Frequency, Monetary) scored with NTILE quintiles.
-- Reference date = day after the last purchase in the data.
WITH ref AS (
    SELECT DATE(MAX(purchase_ts), '+1 day') AS ref_date FROM fact_orders WHERE is_revenue_order = 1
),
base AS (
    SELECT o.customer_unique_id,
           CAST(julianday((SELECT ref_date FROM ref)) - julianday(MAX(o.purchase_ts)) AS INTEGER) AS recency_days,
           COUNT(*)                         AS frequency,
           ROUND(SUM(o.order_value), 2)     AS monetary
    FROM fact_orders o
    WHERE o.is_revenue_order = 1
    GROUP BY o.customer_unique_id
),
scored AS (
    SELECT *,
           NTILE(5) OVER (ORDER BY recency_days DESC)  AS r_score,   -- recent = 5
           CASE WHEN frequency >= 3 THEN 5 WHEN frequency = 2 THEN 4 ELSE 1 END AS f_score,
           NTILE(5) OVER (ORDER BY monetary)           AS m_score
    FROM base
)
SELECT customer_unique_id, recency_days, frequency, monetary, r_score, f_score, m_score,
       CASE
         WHEN f_score >= 4 AND r_score >= 4                 THEN 'Champions'
         WHEN f_score >= 4                                  THEN 'Loyal - lapsing'
         WHEN r_score >= 4 AND m_score >= 4                 THEN 'New high-value'
         WHEN r_score >= 4                                  THEN 'New low-value'
         WHEN r_score = 3                                   THEN 'Needs attention'
         WHEN m_score >= 4                                  THEN 'At risk - high value'
         ELSE                                                    'Hibernating'
       END AS segment
FROM scored;
