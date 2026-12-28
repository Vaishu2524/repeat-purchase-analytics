-- When does the second order arrive? 10-day buckets, with a running share of new customers.
WITH buckets AS (
  SELECT FLOOR((days_to_second - 1) / 10)::INT AS b, COUNT(*) AS customers
  FROM new_customers WHERE repeat_90d GROUP BY 1
)
SELECT (b * 10 + 1) || '-' || (b * 10 + 10) AS days_after_first_order, customers,
       ROUND(SUM(customers) OVER (ORDER BY b)
             / (SELECT COUNT(*) FROM new_customers), 4) AS cumulative_share_of_new
FROM buckets ORDER BY b;
