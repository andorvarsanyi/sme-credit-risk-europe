-- Question: How much did the loan book earn in each year? (EUR million)
-- Income: interest margin on the balance at each quarter end. Losses count in the year of the default. Running a loan costs 0.8% of its balance per year.
WITH b AS (
    SELECT year(quarter_end) AS year, sum(balance) * 0.25 AS average_balance, count(*) / 4 AS average_loans, sum(balance * (interest_rate - funding_rate) / 100) * 0.25 AS margin
    FROM core.fact_balance JOIN core.fact_loan USING (loan_id) GROUP BY 1
), d AS (SELECT year(default_date) AS year, count(*) AS defaults, sum(loss) AS losses FROM core.fact_loan WHERE default_date IS NOT NULL GROUP BY 1)
SELECT year, round(margin / 1e6, 1) AS margin_m, round(average_balance * 0.008 / 1e6, 1) AS running_cost_m, round(losses / 1e6, 1) AS losses_m,
       round((margin - average_balance * 0.008 - losses) / 1e6, 1) AS profit_m, defaults, round(100 * defaults / average_loans, 1) AS default_rate_pct,
       round((margin - average_balance * 0.008 - losses) / 1e6 - lag((margin - average_balance * 0.008 - losses) / 1e6) OVER (ORDER BY year), 1) AS profit_change_m
FROM b JOIN d USING (year) ORDER BY year;
