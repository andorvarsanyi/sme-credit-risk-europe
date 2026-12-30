-- Question: Does the grade separate good from bad loans, and does the price follow the risk?
SELECT grade, count(*) AS loans, round(100 * avg(default_12m) FILTER (known), 2) AS default_12m_pct,
       round(sum(amount * (interest_rate - funding_rate)) / sum(amount), 2) AS margin_pct,
       round(100 * avg((late_payments > 0)::INT), 1) AS had_late_payments_pct,
       round(100 * avg(default_12m) FILTER (known AND late_payments = 0), 2) AS default_clean_history_pct,
       round(100 * avg(default_12m) FILTER (known AND late_payments >= 2), 2) AS default_two_or_more_late_pct
FROM (SELECT *, (coalesce(default_month, 999) <= 12)::INT AS default_12m, months_observed >= 12 AS known FROM core.fact_loan)
JOIN core.dim_grade USING (grade_id) GROUP BY 1 ORDER BY 1;
