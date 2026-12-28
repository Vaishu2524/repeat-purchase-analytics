-- What was removed from the raw file, and what is left?
SELECT
  (SELECT COUNT(*) FROM raw_lines)                                          AS raw_rows,
  (SELECT COUNT(*) FROM raw_lines WHERE CustomerID IS NULL)                 AS rows_without_customer,
  (SELECT COUNT(*) FROM raw_lines WHERE InvoiceNo LIKE 'C%')                AS cancellation_rows,
  (SELECT COUNT(*) FROM lines)                                              AS clean_rows,
  (SELECT COUNT(DISTINCT customer) FROM lines)                              AS customers,
  (SELECT COUNT(*) FROM orders)                                             AS orders,
  (SELECT COUNT(*) FROM new_customers)                                      AS new_customers_with_90d_followup;
