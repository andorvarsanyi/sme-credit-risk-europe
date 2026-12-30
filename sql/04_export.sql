-- Tables for Power BI. Names are written for the reader of the report, not for the database.
COPY (SELECT quarter_end AS "Date", year AS "Year", 'Q' || quarter AS "Quarter", label AS "Year Quarter" FROM core.dim_date ORDER BY 1) TO '{out}/date.parquet';
COPY (SELECT country_id AS "Country ID", country AS "Country", region AS "Region" FROM core.dim_country ORDER BY 1) TO '{out}/country.parquet';
COPY (SELECT sector_id AS "Sector ID", sector AS "Sector" FROM core.dim_sector ORDER BY 1) TO '{out}/sector.parquet';
COPY (SELECT grade_id AS "Grade ID", grade AS "Grade" FROM core.dim_grade ORDER BY 1) TO '{out}/grade.parquet';
COPY (SELECT loan_id AS "Loan ID", last_day(start_date + ((2 - (month(start_date) - 1) % 3) || ' month')::INTERVAL)::DATE AS "Start Quarter", start_year AS "Start Year",
             country_id AS "Country ID", sector_id AS "Sector ID", grade_id AS "Grade ID", amount AS "Amount", term_months AS "Term",
             interest_rate AS "Interest Rate", round(interest_rate - funding_rate, 2) AS "Margin Rate", CASE has_collateral WHEN 1 THEN 'Secured' ELSE 'Unsecured' END AS "Security",
             coalesce(default_month, 0) AS "Default Month", months_observed AS "Months Observed", (default_date IS NOT NULL)::INT AS "Defaulted",
             (coalesce(default_month, 999) <= 12)::INT AS "Default 12M", (months_observed >= 12)::INT AS "Known 12M", coalesce(late_date <= DATE '2025-06-30', false)::INT AS "Was Late",
             balance_years AS "Balance Years", margin AS "Margin", running_cost AS "Running Cost", r.loss AS "Loss", profit AS "Profit", coalesce(balance_at_default, 0) AS "Balance at Default", pd_12m AS "Score PD",
             'Band ' || ntile(10) OVER (ORDER BY pd_12m, loan_id) AS "Score Band", ntile(10) OVER (ORDER BY pd_12m, loan_id)::INT AS "Score Band No"
      FROM core.fact_loan l JOIN core.fact_result r USING (loan_id) JOIN core.fact_score USING (loan_id) ORDER BY 1) TO '{out}/loans.parquet';
-- Balances per quarter, summed over loans of the same kind to keep the file small
COPY (SELECT quarter_end AS "Date", b.country_id AS "Country ID", b.sector_id AS "Sector ID", b.grade_id AS "Grade ID", CASE has_collateral WHEN 1 THEN 'Secured' ELSE 'Unsecured' END AS "Security",
             status AS "Status", count(*)::INT AS "Loans", round(sum(balance), 2) AS "Balance", round(sum(balance * pd_12m), 2) AS "Balance x PD",
             round(sum(balance * (interest_rate - funding_rate) / 100), 2) AS "Yearly Margin"
      FROM core.fact_balance b JOIN core.fact_loan USING (loan_id) JOIN core.fact_score USING (loan_id) GROUP BY ALL ORDER BY ALL) TO '{out}/balance.parquet';
-- Defaults and losses in the quarter in which they happened, for the yearly result of the loan book
COPY (SELECT last_day(default_date + ((2 - (month(default_date) - 1) % 3) || ' month')::INTERVAL)::DATE AS "Date", country_id AS "Country ID", sector_id AS "Sector ID", grade_id AS "Grade ID",
             CASE has_collateral WHEN 1 THEN 'Secured' ELSE 'Unsecured' END AS "Security", count(*)::INT AS "Defaults", round(sum(loss), 2) AS "Loss"
      FROM core.fact_loan WHERE default_date IS NOT NULL GROUP BY ALL ORDER BY ALL) TO '{out}/losses.parquet';
