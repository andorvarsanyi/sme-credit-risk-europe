-- Question: What happens to a loan within the next quarter?
WITH n AS (
    SELECT b.*, lead(status) OVER (PARTITION BY loan_id ORDER BY quarter_end) AS next_status, l.default_date FROM core.fact_balance b JOIN core.fact_loan l USING (loan_id)
), m AS (
    SELECT status, CASE WHEN default_date <= last_day(quarter_end + INTERVAL 3 MONTH) THEN 'Default' WHEN next_status IS NULL THEN 'Repaid' ELSE next_status END AS next
    FROM n WHERE quarter_end < DATE '2025-12-31'
)
SELECT status, count(*) AS loan_quarters, round(100 * avg((next = 'On time')::INT), 1) AS on_time_pct, round(100 * avg((next = 'Late')::INT), 1) AS late_pct,
       round(100 * avg((next = 'Default')::INT), 1) AS default_pct, round(100 * avg((next = 'Repaid')::INT), 1) AS repaid_pct
FROM m GROUP BY 1 ORDER BY 1 DESC;
