"""The new scorecard: a logistic regression for the chance of a default within 12 months.

It is trained on loans that started in 2019 to 2022 and gives every loan a probability.
The notebook tests it on loans that started later.
"""
import numpy as np
import statsmodels.formula.api as smf

FORMULA = "default_12m ~ debt_ratio + log_cover + late + years + log_revenue + long_term + C(sector) + C(region)"
QUERY = """
SELECT loan_id, start_year, grade, sector, region, country, amount, interest_rate, funding_rate, has_collateral, months_observed,
       debt_ratio, ln(interest_cover) AS log_cover, least(late_payments, 3) AS late, least(years_in_business, 25) AS years, ln(annual_revenue / 1e6) AS log_revenue,
       (term_months > 36)::INT AS long_term, (coalesce(default_month, 999) <= 12)::INT AS default_12m, months_observed >= 12 AS outcome_known
FROM core.fact_loan JOIN core.dim_grade USING (grade_id) JOIN core.dim_sector USING (sector_id) JOIN core.dim_country USING (country_id)
ORDER BY loan_id
"""


def load(con):
    return con.sql(QUERY).df()


def fit(loans, last_year=2022):
    """Train on all loans up to last_year whose first 12 months are known."""
    return smf.logit(FORMULA, loans[(loans.start_year <= last_year) & loans.outcome_known]).fit(disp=0)


def recalibrate(p, y, target):
    """Shift the level of the probabilities so that they match recent defaults, without changing the order."""
    logit = lambda v: np.log(v / (1 - v)); shift = 0.0
    for _ in range(50):                                                     # Newton steps
        q = 1 / (1 + np.exp(-(logit(p) + shift))); shift += (y.mean() - q.mean()) / (q * (1 - q)).mean()
    return 1 / (1 + np.exp(-(logit(target) + shift)))


def add_scores(con):
    """Write core.fact_score: the probability of default for every loan, with the level of 2023 and 2024."""
    loans = load(con); loans["p"] = fit(loans).predict(loans).to_numpy()
    recent = loans[loans.start_year.isin([2023, 2024])]
    loans["pd_12m"] = recalibrate(recent.p.to_numpy(), recent.default_12m.to_numpy(), loans.p.to_numpy())
    score = loans[["loan_id", "pd_12m"]].round(6)                           # noqa: F841 (read by DuckDB)
    con.execute("CREATE OR REPLACE TABLE core.fact_score AS SELECT loan_id::INT AS loan_id, pd_12m FROM score")
