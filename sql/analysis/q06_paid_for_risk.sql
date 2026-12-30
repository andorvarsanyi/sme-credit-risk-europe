-- Question: After losses and running costs, where does lending pay off? (loans of 2019 to 2024, results so far)
SELECT coalesce(grade, sector, 'All loans') AS name, CASE WHEN grade IS NOT NULL THEN 'Grade' WHEN sector IS NOT NULL THEN 'Sector' ELSE 'Total' END AS view,
       round(100 * sum(margin) / sum(balance_years), 2) AS margin_pct, round(100 * sum(running_cost) / sum(balance_years), 2) AS running_cost_pct,
       round(100 * sum(r.loss) / sum(balance_years), 2) AS loss_pct, round(100 * sum(profit) / sum(balance_years), 2) AS profit_pct, round(sum(profit) / 1e6, 2) AS profit_m
FROM core.fact_result r JOIN core.fact_loan USING (loan_id) JOIN core.dim_grade USING (grade_id) JOIN core.dim_sector USING (sector_id)
WHERE start_year <= 2024
GROUP BY GROUPING SETS ((grade), (sector), ()) ORDER BY view, name;
