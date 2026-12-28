-- A/B test (Cookie Cats): first gate at level 30 (control) or level 40 (variant).
SELECT version, COUNT(*) AS players,
       SUM(retention_1::INT) AS back_day1, ROUND(AVG(retention_1::INT), 4) AS day1_retention,
       SUM(retention_7::INT) AS back_day7, ROUND(AVG(retention_7::INT), 4) AS day7_retention
FROM ab GROUP BY version ORDER BY version;
