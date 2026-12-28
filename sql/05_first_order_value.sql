-- Do customers with a bigger first order come back more often? Four equal groups.
WITH q AS (
  SELECT *, NTILE(4) OVER (ORDER BY first_value, customer) AS value_group FROM new_customers
)
SELECT value_group, COUNT(*) AS customers,
       ROUND(MIN(first_value), 2) AS min_first_order,
       ROUND(MAX(first_value), 2) AS max_first_order,
       SUM(repeat_90d::INT) AS repeated,
       ROUND(AVG(repeat_90d::INT), 4) AS repeat_rate_90d
FROM q GROUP BY value_group ORDER BY value_group;
