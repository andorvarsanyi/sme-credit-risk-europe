-- Question: Do newer loans default faster than older ones at the same age?
-- Only ages that every loan of the start year has reached are shown.
WITH y AS (SELECT start_year, count(*) AS loans, min(months_observed) AS seen FROM core.fact_loan GROUP BY 1)
SELECT start_year, any_value(loans) AS loans,
       CASE WHEN any_value(seen) >= 6  THEN round(100 * avg((coalesce(default_month, 999) <= 6)::INT), 2)  END AS month_6_pct,
       CASE WHEN any_value(seen) >= 12 THEN round(100 * avg((coalesce(default_month, 999) <= 12)::INT), 2) END AS month_12_pct,
       CASE WHEN any_value(seen) >= 24 THEN round(100 * avg((coalesce(default_month, 999) <= 24)::INT), 2) END AS month_24_pct,
       CASE WHEN any_value(seen) >= 36 THEN round(100 * avg((coalesce(default_month, 999) <= 36)::INT), 2) END AS month_36_pct
FROM core.fact_loan JOIN y USING (start_year) GROUP BY 1 ORDER BY 1;
