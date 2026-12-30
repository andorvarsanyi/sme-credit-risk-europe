-- Question: How much of today's book depends on a few sectors, countries or loans?
WITH b AS (
    SELECT balance, sector, country, ntile(10) OVER (ORDER BY balance DESC) AS decile
    FROM core.fact_balance JOIN core.dim_sector USING (sector_id) JOIN core.dim_country USING (country_id) WHERE quarter_end = DATE '2025-12-31'
), s AS (
    SELECT 'Sector' AS view, sector AS name, sum(balance) AS balance FROM b GROUP BY ALL
    UNION ALL SELECT 'Country', country, sum(balance) FROM b GROUP BY ALL
    UNION ALL SELECT 'Loan size', 'Largest 10% of loans', sum(balance) FILTER (decile = 1) FROM b
), t AS (SELECT sum(balance) AS total FROM b)
SELECT view, name, round(balance / 1e6, 1) AS balance_m, round(100 * balance / total, 1) AS share_pct,
       CASE WHEN view <> 'Loan size' THEN round(1 / sum(pow(balance / total, 2)) OVER (PARTITION BY view), 1) END AS as_many_equal_groups
FROM s, t ORDER BY view, balance DESC;
