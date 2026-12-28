-- After order N, what share of new customers orders again within 90 days?
-- Only orders with a full 90 days of follow-up are counted.
SELECT o.order_no,
       COUNT(*) AS customers,
       SUM((COALESCE(o.next_order_date - o.order_date <= 90, false))::INT) AS ordered_again,
       ROUND(AVG((COALESCE(o.next_order_date - o.order_date <= 90, false))::INT), 4) AS repeat_rate_90d
FROM orders o
JOIN new_customers n USING (customer)
WHERE o.order_date <= (SELECT MAX(order_date) FROM orders) - 90
  AND o.order_no <= 5
GROUP BY o.order_no
ORDER BY o.order_no;
