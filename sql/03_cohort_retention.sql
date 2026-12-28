-- Share of each monthly cohort that ordered in month 0, 1, 2 ... after the first order.
-- Dec 2011 is left out because the file stops on 9 December.
WITH first_month AS (
  SELECT customer, DATE_TRUNC('month', order_date) AS cohort
  FROM orders
  WHERE order_no = 1 AND order_date >= DATE '2011-01-01' AND order_date < DATE '2011-12-01'
), activity AS (
  SELECT DISTINCT f.customer, f.cohort,
         DATE_DIFF('month', f.cohort, DATE_TRUNC('month', o.order_date)) AS month_no
  FROM first_month f JOIN orders o USING (customer)
  WHERE o.order_date < DATE '2011-12-01'
), sizes AS (
  SELECT cohort, COUNT(*) AS cohort_size FROM first_month GROUP BY cohort
)
SELECT STRFTIME(a.cohort, '%Y-%m') AS cohort, s.cohort_size, a.month_no,
       COUNT(*) AS active, ROUND(COUNT(*) / s.cohort_size, 4) AS retention
FROM activity a JOIN sizes s USING (cohort)
GROUP BY a.cohort, s.cohort_size, a.month_no
ORDER BY 1, 3;
