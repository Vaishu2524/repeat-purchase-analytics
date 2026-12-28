-- How much revenue comes from customers who ordered once, against those who came back?
WITH c AS (SELECT customer, COUNT(*) AS n, SUM(revenue) AS revenue FROM orders GROUP BY customer)
SELECT CASE WHEN n = 1 THEN 'one order' ELSE 'two or more' END AS customer_type,
       COUNT(*) AS customers,
       ROUND(COUNT(*) / SUM(COUNT(*)) OVER (), 4) AS share_of_customers,
       ROUND(SUM(revenue), 0) AS revenue,
       ROUND(SUM(revenue) / SUM(SUM(revenue)) OVER (), 4) AS share_of_revenue
FROM c GROUP BY 1 ORDER BY 1;
