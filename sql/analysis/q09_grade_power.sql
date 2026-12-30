-- Question: How well does each piece of information sort the loans by risk?
-- Gini: 0 = no better than chance, 100 = perfect. Computed from the average rank of defaulted loans.
WITH l AS (
    SELECT (coalesce(default_month, 999) <= 12)::INT AS d, grade_id::DOUBLE AS "Current grade", debt_ratio AS "Debt ratio", -interest_cover AS "Interest cover",
           late_payments::DOUBLE AS "Late payments", -years_in_business AS "Years in business", -annual_revenue AS "Revenue", pd_12m AS "New score"
    FROM core.fact_loan JOIN core.fact_score USING (loan_id) WHERE start_year IN (2023, 2024)
), u AS (FROM l UNPIVOT (value FOR information IN (COLUMNS(* EXCLUDE d)))),
r AS (SELECT information, d, rank() OVER w + (count(*) OVER (PARTITION BY information, value) - 1) / 2 AS avg_rank FROM u WINDOW w AS (PARTITION BY information ORDER BY value))
SELECT information, sum(d) AS defaults,
       round(100 * (2 * (sum(avg_rank) FILTER (d = 1) - sum(d) * (sum(d) + 1) / 2) / (sum(d) * sum(1 - d)) - 1), 1) AS gini
FROM r GROUP BY 1 ORDER BY gini DESC;
