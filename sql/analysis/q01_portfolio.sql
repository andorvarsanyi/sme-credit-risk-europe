-- Question: How does the loan book grow, and how much of it is late?
SELECT label AS quarter, count(*) AS loans, round(sum(balance) / 1e6, 1) AS balance_m,
       round(100 * (sum(balance) / lag(sum(balance), 4) OVER w - 1), 1) AS growth_vs_last_year_pct,
       round(100 * sum(balance) FILTER (status = 'Late') / sum(balance), 2) AS late_pct
FROM core.fact_balance JOIN core.dim_date USING (quarter_end)
GROUP BY label, quarter_end WINDOW w AS (ORDER BY quarter_end) ORDER BY quarter_end;
