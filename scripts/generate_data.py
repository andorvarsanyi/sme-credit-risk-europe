"""Create the synthetic source files in data/raw.

The lender, its clients and its figures are invented. Every pattern that was built in on purpose
is listed in data/README.md. Fixed seed: the script always writes the same files.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
rng = np.random.default_rng(7)
N = 26_000
END = np.datetime64("2025-12-31")

# country, iso, region, share of loans, risk (log odds), typical loan size factor
COUNTRIES = [
    ("Germany", "DE", "Central Europe", 0.21, -0.12, 1.15), ("France", "FR", "Western Europe", 0.16, 0.02, 1.05), ("Italy", "IT", "Southern Europe", 0.14, 0.32, 0.90),
    ("Spain", "ES", "Southern Europe", 0.12, 0.22, 0.85), ("Switzerland", "CH", "Central Europe", 0.08, -0.38, 1.45), ("Netherlands", "NL", "Western Europe", 0.08, -0.15, 1.10),
    ("Poland", "PL", "Central Europe", 0.07, 0.10, 0.65), ("Austria", "AT", "Central Europe", 0.06, -0.18, 1.05), ("Belgium", "BE", "Western Europe", 0.04, -0.05, 1.00), ("Portugal", "PT", "Southern Europe", 0.04, 0.26, 0.70),
]
# sector, share, risk, extra risk from mid 2022 on (energy prices and interest rates)
SECTORS = [("Retail", 0.19, 0.12, 0.10), ("Hospitality", 0.12, 0.42, 0.50), ("Construction", 0.15, 0.22, 0.75), ("Manufacturing", 0.16, -0.05, 0.25),
           ("Transport", 0.10, 0.18, 0.35), ("Business services", 0.16, -0.22, 0.05), ("Health", 0.07, -0.60, 0.00), ("Agriculture", 0.05, -0.15, 0.10)]
FUNDING = {2019: 0.6, 2020: 0.5, 2021: 0.4, 2022: 1.4, 2023: 3.4, 2024: 3.3, 2025: 2.4}           # lender's own cost of money, %
MARGIN = {"A": 1.9, "B": 2.7, "C": 3.7, "D": 4.9, "E": 6.1}                                      # price list by grade, %


def expit(x):
    return 1 / (1 + np.exp(-x))


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    c = pd.DataFrame(COUNTRIES, columns=["country", "iso", "region", "share", "risk", "size"]); s = pd.DataFrame(SECTORS, columns=["sector", "share", "risk", "shock"])
    year_w = np.array([0.10, 0.10, 0.14, 0.16, 0.16, 0.17, 0.17])
    year = 2019 + rng.choice(7, N, p=year_w)
    start = np.array([np.datetime64(f"{y}-01-01") for y in year]) + rng.integers(0, 365, N).astype("timedelta64[D]")
    order = np.argsort(start); start, year = start[order], year[order]
    ci, si = rng.choice(len(c), N, p=c.share), rng.choice(len(s), N, p=s.share)

    # what the bank knows when the client applies
    quality = rng.normal(0, 1, N)
    years_in_business = np.clip(rng.gamma(2.0, 5.5, N) + 1.5 * quality, 0.5, 60).round(1)
    revenue = np.exp(rng.normal(13.5, 0.95, N) + 0.15 * quality) * c["size"].to_numpy()[ci]
    debt_ratio = np.clip(58 - 9 * quality + rng.normal(0, 12, N), 8, 98).round(0)
    interest_cover = np.clip(np.exp(1.15 + 0.45 * quality + rng.normal(0, 0.45, N)), 0.2, 25).round(1)
    late = rng.poisson(expit(-1.75 - 0.75 * quality) * 1.5)
    term = rng.choice([12, 24, 36, 48, 60], N, p=[0.12, 0.22, 0.30, 0.20, 0.16])
    amount = (np.clip(revenue * rng.uniform(0.04, 0.22, N), 10_000, 750_000) / 1000).round(0) * 1000
    collateral = np.where(amount > 80_000, rng.random(N) < 0.62, rng.random(N) < 0.28)

    # the current grade looks at size, age and debt, but ignores late payments and interest cover
    points = 0.55 * np.log(revenue / 700_000) + 0.030 * (years_in_business - 11) - 0.028 * (debt_ratio - 58) + rng.normal(0, 0.55, N)
    grade = np.array(list("EDCBA"))[np.digitize(points, np.quantile(points, [0.10, 0.28, 0.55, 0.80]))]

    # true risk in the first 12 months
    x = -4.12 + c.risk.to_numpy()[ci] + s.risk.to_numpy()[si] + 0.026 * (debt_ratio - 58) - 0.75 * np.log(interest_cover / 3.2) + 0.52 * np.minimum(late, 3) \
        - 0.022 * (np.minimum(years_in_business, 25) - 11) - 0.12 * np.log(revenue / 700_000) + 0.10 * (term > 36)

    # monthly hazard: low at first, highest after one to two years, worse after mid 2022
    months = np.arange(1, 61)
    shape = np.interp(months, [1, 3, 9, 18, 30, 60], [0.15, 0.45, 1.05, 1.35, 1.0, 0.55]) / 12
    m0 = (start.astype("datetime64[M]") - np.datetime64("2019-01", "M")).astype(int)
    default_m = np.zeros(N, int)
    for k, sh in zip(months, shape):
        cal = m0 + k
        shock = np.interp(cal, [0, 14, 18, 26, 41, 50, 66, 78, 84], [0, 0, 0.35, 0.05, 0.05, 0.55, 0.60, 0.35, 0.30]) + np.interp(cal, [41, 50, 72, 84], [0, 1, 1, 0.7]) * s.shock.to_numpy()[si]
        hit = (default_m == 0) & (k < term) & (rng.random(N) < np.clip(expit(x + shock) * sh, 0, 0.5))
        default_m[hit] = k
    repaid_early = np.where((rng.random(N) < 0.11), (term * rng.uniform(0.3, 0.9, N)).astype(int), 0)
    repaid_early = np.where((repaid_early > 0) & ((default_m == 0) | (repaid_early < default_m)), repaid_early, 0); default_m = np.where(repaid_early > 0, 0, default_m)
    addm = lambda d, k: (d.astype("datetime64[M]") + k).astype("datetime64[D]") + (d - d.astype("datetime64[M]").astype("datetime64[D]")).astype(int).clip(0, 27)
    default_on = addm(start, default_m); early_on = addm(start, repaid_early)
    # first payment 30 days late: most defaults show it one to four months before, some loans recover
    warn_m = np.where(default_m > 1, np.maximum(default_m - rng.integers(1, 5, N), 1), 0); warn_m = np.where((default_m > 0) & (rng.random(N) < 0.18), 0, warn_m)
    recovered = (default_m == 0) & (rng.random(N) < expit(-3.0 + 0.45 * (x + 4.1)) * term / 30); warn_m = np.where(recovered, (term * rng.uniform(0.1, 0.8, N)).astype(int).clip(1), warn_m)
    warn_on = addm(start, warn_m)
    lgd = np.clip(np.where(collateral, rng.beta(2.4, 5.0, N), rng.beta(5.2, 3.4, N)) + 0.05 * (np.array(s.sector)[si] == "Construction"), 0.02, 0.98)

    funding = np.array([FUNDING[y] for y in year])
    rate = funding + np.array([MARGIN[g] for g in grade]) - 0.45 * collateral + rng.normal(0, 0.25, N)
    show = lambda d, ok: np.where(ok & (d <= END), d.astype(str), "")
    loans = pd.DataFrame({
        "loan_id": np.arange(1, N + 1), "start_date": start.astype(str), "country": c.iso.to_numpy()[ci], "sector": s.sector.to_numpy()[si], "amount": amount.astype(int), "term_months": term,
        "interest_rate": rate.round(2), "funding_rate": funding, "grade": grade, "collateral": np.where(collateral, "yes", "no"), "years_in_business": years_in_business, "annual_revenue": revenue.round(-3).astype(int),
        "debt_ratio": debt_ratio.astype(int), "interest_cover": interest_cover, "late_payments": np.minimum(late, 6),
    })
    events = pd.DataFrame({"loan_id": loans.loan_id, "first_30_days_late": show(warn_on, warn_m > 0), "default_date": show(default_on, default_m > 0), "early_repayment": show(early_on, repaid_early > 0),
                           "loss_share": np.where((default_m > 0) & (default_on <= END), lgd.round(3).astype(str), "")})
    events = events[(events[["first_30_days_late", "default_date", "early_repayment"]] != "").any(axis=1)]

    # the kind of mess a real export has
    k = rng.random(N) < 0.015; loans.loc[k, "sector"] = loans.loc[k, "sector"].str.upper()
    k = rng.random(N) < 0.010; loans.loc[k, "country"] = " " + loans.loc[k, "country"].str.lower()
    loans["interest_rate"] = loans.interest_rate.map(lambda v: f"{v:.2f}".replace(".", ","))                       # decimal comma
    loans = pd.concat([loans, loans.sample(120, random_state=1)]).sort_values("loan_id", kind="stable")           # exported twice
    test = loans.head(15).assign(loan_id=range(990_001, 990_016), amount=1)                                        # test entries
    pd.concat([loans, test]).to_csv(RAW / "loans.csv", index=False)
    events.to_csv(RAW / "events.csv", index=False)
    c[["country", "iso", "region"]].to_csv(RAW / "countries.csv", index=False)
    print(f"{len(loans):,} loan rows, {len(events):,} event rows")


if __name__ == "__main__":
    main()
