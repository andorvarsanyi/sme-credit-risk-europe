-- Typed star schema: one row per loan, and one row per loan and quarter for the balance.
CREATE SCHEMA IF NOT EXISTS core;

CREATE OR REPLACE TABLE core.dim_country AS
SELECT row_number() OVER (ORDER BY country)::INT AS country_id, country, iso, region FROM staging.countries;

CREATE OR REPLACE TABLE core.dim_sector AS
SELECT row_number() OVER (ORDER BY sector)::INT AS sector_id, sector
FROM (SELECT DISTINCT upper(sector[1]) || lower(sector[2:]) AS sector FROM staging.loans);

CREATE OR REPLACE TABLE core.dim_grade AS
SELECT * FROM (VALUES (1, 'A'), (2, 'B'), (3, 'C'), (4, 'D'), (5, 'E')) t(grade_id, grade);

CREATE OR REPLACE TABLE core.dim_date AS
SELECT last_day(d)::DATE AS quarter_end, year(d)::INT AS year, quarter(d)::INT AS quarter, year(d) || ' Q' || quarter(d) AS label
FROM range(DATE '2019-03-01', DATE '2026-01-01', INTERVAL 3 MONTH) t(d);

-- One row per loan. Cleaning: double exports and test entries out, decimal comma, one spelling per code.
CREATE OR REPLACE TABLE core.fact_loan AS
WITH l AS (
    SELECT DISTINCT * FROM staging.loans WHERE amount::INT > 1
)
SELECT l.loan_id::INT AS loan_id, l.start_date::DATE AS start_date, year(l.start_date::DATE)::INT AS start_year, c.country_id, s.sector_id, g.grade_id,
       l.amount::DOUBLE AS amount, l.term_months::INT AS term_months, replace(l.interest_rate, ',', '.')::DOUBLE AS interest_rate, l.funding_rate::DOUBLE AS funding_rate,
       (l.collateral = 'yes')::INT AS has_collateral, l.years_in_business::DOUBLE AS years_in_business, l.annual_revenue::DOUBLE AS annual_revenue,
       l.debt_ratio::DOUBLE AS debt_ratio, l.interest_cover::DOUBLE AS interest_cover, l.late_payments::INT AS late_payments,
       nullif(e.first_30_days_late, '')::DATE AS late_date, nullif(e.default_date, '')::DATE AS default_date, nullif(e.early_repayment, '')::DATE AS early_date,
       nullif(e.loss_share, '')::DOUBLE AS loss_share,
       datediff('month', l.start_date::DATE, nullif(e.default_date, '')::DATE)::INT AS default_month,
       datediff('month', l.start_date::DATE, DATE '2025-12-31')::INT AS months_observed
FROM l LEFT JOIN staging.events e USING (loan_id)
JOIN core.dim_country c ON c.iso = upper(trim(l.country))
JOIN core.dim_sector  s ON s.sector = upper(l.sector[1]) || lower(l.sector[2:])
JOIN core.dim_grade   g USING (grade);

-- What is still owed after k monthly instalments of an annuity loan
CREATE OR REPLACE MACRO balance_after(amount, rate, term, k) AS
    CASE WHEN k >= term THEN 0 ELSE amount * (1 - (pow(1 + rate / 1200, k) - 1) / (pow(1 + rate / 1200, term) - 1)) END;

-- Balance when the loan defaulted, and what was lost of it
ALTER TABLE core.fact_loan ADD COLUMN balance_at_default DOUBLE;
ALTER TABLE core.fact_loan ADD COLUMN loss DOUBLE;
UPDATE core.fact_loan SET balance_at_default = round(balance_after(amount, interest_rate, term_months, default_month), 2) WHERE default_date IS NOT NULL;
UPDATE core.fact_loan SET loss = round(coalesce(balance_at_default * loss_share, 0), 2);

-- One row per loan and quarter end while the loan is on the books
CREATE OR REPLACE TABLE core.fact_balance AS
SELECT d.quarter_end, l.loan_id, l.country_id, l.sector_id, l.grade_id,
       round(balance_after(amount, interest_rate, term_months, datediff('month', start_date, d.quarter_end)), 2) AS balance,
       CASE WHEN late_date <= d.quarter_end AND (default_date IS NOT NULL OR d.quarter_end < late_date + INTERVAL 6 MONTH) THEN 'Late' ELSE 'On time' END AS status
FROM core.fact_loan l
JOIN core.dim_date d ON d.quarter_end >= l.start_date
WHERE datediff('month', start_date, d.quarter_end) < term_months
  AND (default_date IS NULL OR d.quarter_end < default_date)
  AND (early_date   IS NULL OR d.quarter_end < early_date);

-- What each loan has earned so far. Assumption: running a loan costs 0.8% of its balance per year.
CREATE OR REPLACE TABLE core.fact_result AS
SELECT l.loan_id, round(coalesce(sum(b.balance), 0) * 0.25, 2) AS balance_years,
       round(coalesce(sum(b.balance), 0) * 0.25 * (l.interest_rate - l.funding_rate) / 100, 2) AS margin,
       round(coalesce(sum(b.balance), 0) * 0.25 * 0.008, 2) AS running_cost, l.loss
FROM core.fact_loan l LEFT JOIN core.fact_balance b USING (loan_id)
GROUP BY l.loan_id, l.interest_rate, l.funding_rate, l.loss;
ALTER TABLE core.fact_result ADD COLUMN profit DOUBLE;
UPDATE core.fact_result SET profit = round(margin - running_cost - loss, 2);
