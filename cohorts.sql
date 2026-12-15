-- One purchase day per identified buyer. Extra invoice lines, split shipments
-- and separate invoices on the same day cannot create an instant repeat.
WITH ranked AS (
  SELECT buyer, day, ROW_NUMBER() OVER (PARTITION BY buyer ORDER BY day) AS rn
  FROM purchases
), events AS (
  SELECT buyer, MIN(day) AS first_day,
         MAX(CASE WHEN rn = 2 THEN day END) AS next_day
  FROM ranked GROUP BY buyer
), windows(days) AS (VALUES (30), (60), (90)),
risk_sets AS (
  SELECT substr(first_day, 1, 7) AS cohort, days,
         julianday(:end_day) - julianday(first_day) >= days AS eligible,
         COALESCE(julianday(next_day) - julianday(first_day) <= days, 0) AS returned
  FROM events CROSS JOIN windows
)
SELECT cohort, days, COUNT(*) AS buyers, SUM(returned) AS observed_returns,
       SUM(eligible) AS eligible, SUM(eligible * returned) AS eligible_returns
FROM risk_sets GROUP BY cohort, days ORDER BY cohort, days;
