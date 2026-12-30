-- Question: How much is lost when a loan defaults, with and without security?
SELECT CASE grouping(has_collateral) WHEN 1 THEN 'All' ELSE CASE has_collateral WHEN 1 THEN 'Secured' ELSE 'Unsecured' END END AS security, count(*) AS defaults,
       round(sum(balance_at_default) / 1e6, 1) AS owed_m, round(sum(loss) / 1e6, 1) AS lost_m, round(100 * sum(loss) / sum(balance_at_default), 1) AS loss_share_pct,
       round(avg(interest_rate - funding_rate), 2) AS margin_pct
FROM core.fact_loan WHERE default_date IS NOT NULL GROUP BY ROLLUP (has_collateral) ORDER BY 1;
