# SME Credit Risk Europe

**Which business loans will default, are we paid enough for the risk, and what would a bad year cost? An end-to-end credit risk analysis in SQL (DuckDB), Python and Power BI**

Andor Varsanyi · MSc Banking and Finance · ZHAW School of Management and Law

🌐 [See all my projects on my portfolio website](https://andorvarsanyi.github.io)

**📊 [Open the interactive Power BI dashboard](https://app.powerbi.com/view?r=eyJrIjoiNTNjODE3YzItYTFhYS00MDFmLTk2MDUtODNkMTAwNTg2YTI3IiwidCI6ImEyYjcwMWExLWE0OTUtNDM4Zi04MGQ4LWE3ZDZiMWJhNWE3YiJ9)** · **📄 [Read the report as PDF](reports/dashboard/dashboard.pdf)** (all pages, no software needed)

SQL (CTEs, window functions, macros, `GROUPING SETS`) · star-schema modelling and data-quality testing · Power BI (DAX, Azure Maps, SVG measures, scenario slider) · Python (pandas, statsmodels, scikit-learn) · credit scoring · out-of-time testing · calibration · Monte Carlo simulation · Basel formula · pytest and GitHub Actions

![Python](https://img.shields.io/badge/Python-statistics-blue) ![DuckDB](https://img.shields.io/badge/DuckDB-SQL-yellow) ![DAX](https://img.shields.io/badge/DAX-58%20measures-118DFF) ![Tests](https://img.shields.io/badge/tests-pytest-brightgreen) ![Data](https://img.shields.io/badge/data-synthetic-lightgrey) [![Power BI dashboard](https://img.shields.io/badge/Power%20BI-Interactive%20dashboard-F2C811?logo=powerbi&logoColor=black)](https://app.powerbi.com/view?r=eyJrIjoiNTNjODE3YzItYTFhYS00MDFmLTk2MDUtODNkMTAwNTg2YTI3IiwidCI6ImEyYjcwMWExLWE0OTUtNDM4Zi04MGQ4LWE3ZDZiMWJhNWE3YiJ9)

### Quick access

- 📊 **Interactive dashboard:** [open it online](https://app.powerbi.com/view?r=eyJrIjoiNTNjODE3YzItYTFhYS00MDFmLTk2MDUtODNkMTAwNTg2YTI3IiwidCI6ImEyYjcwMWExLWE0OTUtNDM4Zi04MGQ4LWE3ZDZiMWJhNWE3YiJ9)
- 📄 **PDF report:** [`reports/dashboard/dashboard.pdf`](reports/dashboard/dashboard.pdf)
- 💾 **Power BI file:** [`powerbi/SMECreditRiskEurope.pbix`](powerbi/SMECreditRiskEurope.pbix) (data included) · [project files](powerbi/) as readable text
- 🗄 **SQL pipeline:** [`sql/`](sql/): staging → [star schema](sql/02_model.sql) → [data-quality checks](sql/03_data_quality.sql) → [scorecard](src/credit/scorecard.py) → Power BI export
- 🔎 **11 analysis queries:** [`sql/analysis/`](sql/analysis/), one business question each ([overview](#how-it-is-built))
- 🐍 **Python notebook:** [`notebooks/credit_risk.ipynb`](notebooks/credit_risk.ipynb) *(executed, with all outputs)*
- 📈 **Results:** [`reports/tables/`](reports/tables/) (one CSV per query) · [`reports/figures/`](reports/figures/) (14 charts) · [`reports/results.json`](reports/results.json)
- ✅ **Tests:** [`tests/`](tests/): SQL checked against a small fixture with known answers, against the dashboard numbers and against this README
- 🔁 **Reproduce:** [a few commands](#reproduce), no database server needed

> **The data is synthetic.** The lender, its clients and its figures are invented, and some patterns were [built in on purpose](data/README.md). The findings show the method, not a real company.

[![Dashboard: loan book](reports/dashboard/1_loan_book.png)](https://app.powerbi.com/view?r=eyJrIjoiNTNjODE3YzItYTFhYS00MDFmLTk2MDUtODNkMTAwNTg2YTI3IiwidCI6ImEyYjcwMWExLWE0OTUtNDM4Zi04MGQ4LWE3ZDZiMWJhNWE3YiJ9)

<sub>Click the picture to open the live dashboard.</sub>

## The situation

A lender has 11,671 open loans to small and medium-sized firms in 10 European countries, EUR 958 million in total (+3.5% in a year). Defaults have risen since 2022: 4.5% of the loans started in 2024 defaulted within 12 months, against 2.5% in 2021. Management wants to know which loans are dangerous, whether the interest covers the risk, and how bad a bad year could get.

## Key findings

| Question | Answer |
|---|---|
| Does the loan book earn money? | **Not in every year.** Profit fell from EUR 6.4 million in 2021 to a loss of 1.3 million in 2024. In 2025 it was back at 3.1 million. |
| Does the current grade work? | **Yes, but not well.** 1.4% of A loans and 6.6% of E loans default within a year. The debt ratio alone sorts loans better (Gini 32 against 26). |
| Can it be improved? | **Clearly.** A simple score reaches a Gini of 45 on loans it has never seen. Its riskiest fifth holds 49% of all defaults, the grade's riskiest fifth 33%. |
| Who was hit by the shock? | **Construction and hospitality.** Their default rates rose from 2.9% to 7.5% and from 3.5% to 7.1%. |
| Are we paid for the risk? | **By grade yes, by sector no.** Every sector pays about the same margin, but construction has cost EUR 2.8 million more than it earned. |
| Is there a warning? | **Yes, about three months ahead.** 80% of defaults follow a payment that is 30 days late, and 65% of loans with such a payment end in default. |
| How bad can a year get? | **One year in 1,000 costs more than EUR 80.3 million**, five times the expected loss of EUR 16.0 million. |

![Paid for risk](reports/figures/fig05_paid_for_risk.png)

## A better score, tested on later loans

The new score is a logistic regression with eight pieces of information the lender already has. It learned from 12,899 loans of 2019 to 2022 and was tested on 8,561 loans of 2023 and 2024, a much worse time. It leads the grade by 19 Gini points (95% range 14 to 25). A more complex model, gradient boosting, reached only 41. The simple one is therefore the better choice, because every refusal has to be explained.

![New score](reports/figures/fig10_new_score.png)

**The order was right, the level was not.** As trained, the score expected 3.0% defaults in 2024, but 4.5% came. Shifting the level with the results of 2023 repairs this (test of fit: p = 0.25). A score has to be checked every year, even if it sorts well.

![Calibration](reports/figures/fig11_calibration.png)

## Is the price right?

The expected loss explains only 18% of the differences in margin. The riskiest tenth of loans costs 7.9% of the balance per year and pays 4.6%. Refusing the riskiest tenth by score would have raised the profit on the loans of 2023 and 2024 from EUR 3.9 million to EUR 7.9 million. Refusing a tenth by grade would have lowered it to EUR 3.2 million.

![Cut-off](reports/figures/fig13_cut_off.png)

## What would a bad year cost?

![Bad year](reports/figures/fig14_bad_year.png)

Defaults come in waves, because firms depend on the same economy. A simulation of 40,000 years with the correlations of the Basel rules shows that losses exceed the yearly income of EUR 17.6 million in about 34% of years. The simulated 1-in-1,000 loss (EUR 80.3 million) and the Basel formula (EUR 79.7 million) agree closely.

## What I would recommend

1. **Replace the grade with the new score.** It is just as easy to explain.
2. **Price by sector too.** Construction pays a margin of 2.64% and health 2.60%, but their losses are 2.28% and 0.77%.
3. **Refuse or reprice the riskiest tenth.** 30% of loans do not earn their expected loss and running cost.
4. **Call the client at the first late payment.** There are 89 days to act in the typical case.
5. **Ask for security.** With it, 33% of the debt is lost at default, without it 61%.
6. **Watch the largest loans.** 10% of loans hold 43% of the money.

## The dashboard

Three pages with a year selector (2019 to 2025) and filters that work on all of them. The figure cards on the first page are buttons: a click changes the map and the sector table.

**Reading the colours:** 🟢 green means better or a profit, 🔴 red means worse or a loss.

**Loan Book.** What the bank earned and lost in each year, on the map and by sector

![Loan Book](reports/dashboard/1_loan_book.png)

**Price and Risk.** Where the margin does not cover the risk, how fast the loans of a year default, seven years by sector, and how much earlier the new score finds bad loans

![Price and Risk](reports/dashboard/2_price_and_risk.png)

**Stress Test.** A slider raises the defaults. The gauge, the result of each sector and the break-even curve follow

![Stress Test](reports/dashboard/3_stress_test.png)

## More charts from SQL and Python

<table>
<tr>
<td width="50%"><img src="reports/figures/fig02_vintages.png"><br><sub>Loans started since 2022 default faster</sub></td>
<td width="50%"><img src="reports/figures/fig04_sectors.png"><br><sub>Sectors before and after the shock</sub></td>
</tr>
<tr>
<td><img src="reports/figures/fig03_grades.png"><br><sub>The grade ignores late payments</sub></td>
<td><img src="reports/figures/fig09_grade_power.png"><br><sub>How well each piece of information sorts loans</sub></td>
</tr>
<tr>
<td><img src="reports/figures/fig12_price_and_risk.png"><br><sub>Margin and expected loss</sub></td>
<td><img src="reports/figures/fig08_security.png"><br><sub>What security is worth</sub></td>
</tr>
<tr>
<td><img src="reports/figures/fig07_early_warning.png"><br><sub>Late payments as a warning</sub></td>
<td><img src="reports/figures/fig06_concentration.png"><br><sub>How well the money is spread</sub></td>
</tr>
<tr>
<td><img src="reports/figures/fig01_portfolio.png"><br><sub>Growth and late payments</sub></td>
<td></td>
</tr>
</table>

## How it is built

```mermaid
flowchart LR
    A[3 raw CSV files] --> B[staging<br/>all text]
    B --> C[core<br/>typed star schema]
    C --> D[quality checks<br/>build stops on failure]
    C --> S[scorecard<br/>probability per loan]
    C --> E[11 SQL queries<br/>tables and charts]
    S --> F[Python notebook<br/>tests and simulation]
    S --> G[Parquet export]
    G --> H[Power BI model<br/>58 DAX measures]
```

```mermaid
erDiagram
    DATE ||--o{ BALANCES : quarter
    COUNTRY ||--o{ BALANCES : country
    SECTOR ||--o{ BALANCES : sector
    GRADE ||--o{ BALANCES : grade
    DATE ||--o{ LOANS : "start quarter"
    COUNTRY ||--o{ LOANS : country
    SECTOR ||--o{ LOANS : sector
    GRADE ||--o{ LOANS : grade
```

The balances per quarter are not in the source data. SQL calculates them from the loan terms with the formula for equal monthly instalments.

| Decision | Why |
|---|---|
| Default rates use only loans that could be observed for 12 months | Counting younger loans as "healthy" would make the rate look too good |
| The score is tested on later years, not on a random part | It has to work in an economy it has not seen |
| Curves by start year stop where the youngest loan stops | Otherwise they would bend down for no reason |
| The level of the score is adjusted, the order is not | Sorting and counting are two different abilities |
| Running cost of 0.8% per year is an assumption | Without it, almost every loan would look profitable |
| Power BI reads the SQL output | One definition per number; [tests](tests/test_project.py) compare the dashboard cards with SQL |

<details>
<summary><b>SQL example:</b> how well does each piece of information sort loans? (Gini in one query)</summary>

```sql
WITH l AS (
    SELECT (coalesce(default_month, 999) <= 12)::INT AS d, grade_id::DOUBLE AS "Current grade", debt_ratio AS "Debt ratio", pd_12m AS "New score"
    FROM core.fact_loan JOIN core.fact_score USING (loan_id) WHERE start_year IN (2023, 2024)
), u AS (FROM l UNPIVOT (value FOR information IN (COLUMNS(* EXCLUDE d)))),
r AS (SELECT information, d, rank() OVER w + (count(*) OVER (PARTITION BY information, value) - 1) / 2 AS avg_rank
      FROM u WINDOW w AS (PARTITION BY information ORDER BY value))
SELECT information, sum(d) AS defaults,
       round(100 * (2 * (sum(avg_rank) FILTER (d = 1) - sum(d) * (sum(d) + 1) / 2) / (sum(d) * sum(1 - d)) - 1), 1) AS gini
FROM r GROUP BY 1 ORDER BY gini DESC;
```
</details>

<details>
<summary><b>DAX example:</b> losses in the chosen scenario</summary>

```dax
Stressed Loss m =
VAR _D = MAX ( 'Date'[Date] )                      -- end of the selected year
VAR _All = SELECTEDVALUE ( Hit[Order], 0 ) = 0
RETURN
    SUMX (
        VALUES ( Sector[Sector] ),
        VAR _F = IF ( _All || Sector[Sector] IN { "Construction", "Hospitality" }, [Factor], 1 )
        RETURN
            SUMX (
                VALUES ( Security[Security] ),
                _F * MIN ( [LGD by Security] + [Loss Share Add], 1 )
                    * CALCULATE ( SUM ( Balances[Balance x PD] ), 'Date'[Date] = _D )
            )
    ) / 1000000
```
</details>

<details>
<summary><b>The 11 SQL queries</b></summary>

| # | Business question | Main techniques |
|---|---|---|
| [q01](sql/analysis/q01_portfolio.sql) | How does the loan book grow? | `LAG` over four quarters |
| [q02](sql/analysis/q02_vintages.sql) | Do newer loans default faster? | cohorts with a follow-up rule |
| [q03](sql/analysis/q03_grades.sql) | Does the grade separate good from bad loans? | `FILTER` on known outcomes |
| [q04](sql/analysis/q04_sectors_before_after.sql) | Which sectors were hit? | before and after, z-scores |
| [q05](sql/analysis/q05_concentration.sql) | How concentrated is the book? | `NTILE`, Herfindahl index |
| [q06](sql/analysis/q06_paid_for_risk.sql) | Where does lending pay off? | `GROUPING SETS` |
| [q07](sql/analysis/q07_early_warning.sql) | Is a late payment a useful warning? | conditional shares, `median` |
| [q08](sql/analysis/q08_security.sql) | What is security worth? | `ROLLUP` |
| [q09](sql/analysis/q09_grade_power.sql) | How well does each piece of information sort loans? | `UNPIVOT`, average ranks, Gini |
| [q10](sql/analysis/q10_status_changes.sql) | What happens to a loan in the next quarter? | `LEAD`, transition matrix |
| [q11](sql/analysis/q11_result_of_the_year.sql) | How much did the loan book earn in each year? | two facts on one calendar, `LAG` |
</details>

## Open the dashboard

* **Online:** the [interactive dashboard](https://app.powerbi.com/view?r=eyJrIjoiNTNjODE3YzItYTFhYS00MDFmLTk2MDUtODNkMTAwNTg2YTI3IiwidCI6ImEyYjcwMWExLWE0OTUtNDM4Zi04MGQ4LWE3ZDZiMWJhNWE3YiJ9).
* **Quickest:** the [PDF](reports/dashboard/dashboard.pdf).
* **In Power BI Desktop (free):** download [`SMECreditRiskEurope.pbix`](powerbi/SMECreditRiskEurope.pbix). The data is included.
* **As source code:** open [`SMECreditRiskEurope.pbip`](powerbi/SMECreditRiskEurope.pbip). Under *Transform data → Edit parameters*, set `DataFolder` to the full path of `data\model` on your computer, then refresh.

## Reproduce

Needs Python 3.12 or newer.

```bash
git clone https://github.com/andorvarsanyi/sme-credit-risk-europe.git
cd sme-credit-risk-europe
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/build_db.py          # raw CSV -> star schema -> quality checks -> score -> Power BI tables
python scripts/run_analysis.py      # 11 queries -> tables and charts
jupyter nbconvert --to notebook --execute --inplace notebooks/credit_risk.ipynb
pytest -q                           # model, Power BI and README checks
```

## Limitations

* **Synthetic data.** The weak grade, the shock after 2022 and the equal margins across sectors were built in. [`data/README.md`](data/README.md) lists every such pattern.
* **Only granted loans are known.** How refused applications would have done is not in the data, so the score says nothing about them.
* **Some results are not final.** Loans of 2023 and 2024 are still running, and more losses will come.
* **The score in the dashboard also contains loans it was trained on.** The fair test on unseen loans is in the notebook.
* **The stress test keeps the income fixed.** In a real recession, lending and margins would change too.
* **Funding rates and running costs are assumptions.** The capital figure ignores that long loans need more capital under Basel.

## Repository

```
├── data/raw, data/model        synthetic source files, cleaned star schema (Parquet)
├── sql/                        staging, model, quality checks, export, analysis/q01 to q11
├── scripts/                    build_db.py, run_analysis.py, generate_data.py
├── notebooks/                  credit_risk.ipynb
├── powerbi/                    .pbix file and the same report as a text project (.pbip)
├── reports/                    dashboard pages, 14 figures, query results, results.json
├── src/credit/                 scorecard, chart style and helpers
└── tests/                      pytest, run by GitHub Actions on every push
```

## More projects

[Online Shop Europe](https://github.com/andorvarsanyi/online-shop-europe) · [Plan vs Actual Europe](https://github.com/andorvarsanyi/plan-vs-actual-europe) · [Swiss Bank: Advisor Performance](https://github.com/andorvarsanyi/swiss-bank-advisor-performance) · [Swiss Bank: Employee Turnover](https://github.com/andorvarsanyi/swiss-bank-employee-turnover)

**Andor Varsanyi** · Banking and Finance MSc · School of Management and Law, ZHAW Zurich University of Applied Sciences · Code: MIT license
