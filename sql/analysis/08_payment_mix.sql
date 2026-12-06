-- Payment method mix and instalment behaviour.
SELECT p.payment_type,
       COUNT(DISTINCT p.order_id)                                        AS orders,
       ROUND(SUM(p.payment_value), 2)                                    AS amount_paid,
       ROUND(100.0 * SUM(p.payment_value) / SUM(SUM(p.payment_value)) OVER (), 1) AS share_of_value_pct,
       ROUND(AVG(p.payment_value), 2)                                    AS avg_payment,
       ROUND(AVG(p.installments), 1)                                     AS avg_installments
FROM fact_payments p
JOIN fact_orders o ON o.order_id = p.order_id
WHERE o.is_revenue_order = 1
GROUP BY p.payment_type
ORDER BY amount_paid DESC;
