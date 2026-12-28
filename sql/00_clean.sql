-- Turn raw invoice lines into one row per customer per order day.
-- {retail} and {ab} are replaced with file paths by db.py.
CREATE OR REPLACE VIEW raw_lines AS
SELECT * FROM read_csv('{retail}', header = true,
  types = {'InvoiceNo': 'VARCHAR', 'StockCode': 'VARCHAR',
           'InvoiceDate': 'VARCHAR', 'CustomerID': 'VARCHAR'});

-- Keep real product purchases by known customers.
-- Dropped: rows with no customer, cancellations (invoice starts with C), zero or
-- negative quantity or price, non-product codes such as POST or BANK CHARGES,
-- and exact duplicate rows.
CREATE OR REPLACE TABLE lines AS
SELECT DISTINCT
  InvoiceNo AS invoice, StockCode AS sku, CustomerID AS customer, Country AS country,
  Quantity AS qty, UnitPrice AS price,
  strptime(InvoiceDate, '%m/%d/%Y %-H:%M') AS ts
FROM raw_lines
WHERE CustomerID IS NOT NULL
  AND InvoiceNo NOT LIKE 'C%'
  AND Quantity > 0 AND UnitPrice > 0
  AND regexp_matches(StockCode, '^[0-9]{5}');

-- Several invoices on one day count as one order.
CREATE OR REPLACE TABLE orders AS
SELECT customer, ts::DATE AS order_date,
       SUM(qty * price) AS revenue,
       COUNT(DISTINCT sku) AS products,
       ROW_NUMBER() OVER (PARTITION BY customer ORDER BY ts::DATE) AS order_no,
       LEAD(ts::DATE) OVER (PARTITION BY customer ORDER BY ts::DATE) AS next_order_date
FROM lines
GROUP BY customer, ts::DATE;

-- New customers. The file starts on 1 Dec 2010, so someone first seen in December
-- may be an old customer. That month is a washout: only customers first seen from
-- 1 Jan 2011 count as new, and each must have a full 90 days of follow-up.
CREATE OR REPLACE TABLE new_customers AS
SELECT customer, order_date AS first_date, revenue AS first_value,
       products AS first_products, next_order_date AS second_date,
       next_order_date - order_date AS days_to_second,
       COALESCE(next_order_date - order_date <= 90, false) AS repeat_90d
FROM orders
WHERE order_no = 1
  AND order_date >= DATE '2011-01-01'
  AND order_date <= (SELECT MAX(order_date) FROM orders) - 90;

CREATE OR REPLACE TABLE ab AS SELECT * FROM read_csv('{ab}', header = true);
