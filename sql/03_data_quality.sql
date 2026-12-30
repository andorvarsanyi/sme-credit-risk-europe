-- Every check returns the number of bad rows. The build stops if one of them is not zero.
SELECT * FROM (
    SELECT 'loans: duplicate keys' AS check_name, count(*) - count(DISTINCT loan_id) AS bad_rows FROM core.fact_loan
    UNION ALL SELECT 'loans: lost while cleaning',
        abs((SELECT count(DISTINCT loan_id) FROM staging.loans WHERE amount::INT > 1) - (SELECT count(*) FROM core.fact_loan))
    UNION ALL SELECT 'events without a loan', count(*) FROM staging.events e WHERE e.loan_id::INT NOT IN (SELECT loan_id FROM core.fact_loan)
    UNION ALL SELECT 'default before the loan started', count(*) FROM core.fact_loan WHERE default_date < start_date
    UNION ALL SELECT 'default after the end of the data', count(*) FROM core.fact_loan WHERE default_date > DATE '2025-12-31'
    UNION ALL SELECT 'late payment after the default', count(*) FROM core.fact_loan WHERE late_date > default_date
    UNION ALL SELECT 'defaulted and repaid early', count(*) FROM core.fact_loan WHERE default_date IS NOT NULL AND early_date IS NOT NULL
    UNION ALL SELECT 'default without a loss share', count(*) FROM core.fact_loan WHERE (default_date IS NULL) <> (loss_share IS NULL)
    UNION ALL SELECT 'loss larger than the balance', count(*) FROM core.fact_loan WHERE loss > balance_at_default + 0.01
    UNION ALL SELECT 'implausible interest rate', count(*) FROM core.fact_loan WHERE interest_rate NOT BETWEEN 0.5 AND 15
    UNION ALL SELECT 'balance above the loan amount', count(*) FROM core.fact_balance b JOIN core.fact_loan USING (loan_id) WHERE balance > amount + 0.01 OR balance < 0
    UNION ALL SELECT 'balance: duplicate quarters', count(*) - count(DISTINCT (loan_id, quarter_end)) FROM core.fact_balance
);
