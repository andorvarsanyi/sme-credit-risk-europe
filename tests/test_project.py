"""Checks on the model, the dashboard and the README. Run with: pytest -q"""
import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_db import build
from credit.scorecard import add_scores, recalibrate

README = (ROOT / "README.md").read_text(encoding="utf-8")
RESULTS = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
CARDS = json.loads((ROOT / "reports" / "dashboard" / "cards.json").read_text(encoding="utf-8"))       # read from the published report
MODEL = next((ROOT / "powerbi").glob("*.SemanticModel")) / "definition"
REPORT = next((ROOT / "powerbi").glob("*.Report")) / "definition"


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    checks, failed = build(c)
    assert len(failed) == 0, failed.to_string()
    add_scores(c)
    return c


def query(con, name):
    file = next((ROOT / "sql" / "analysis").glob(f"{name}_*.sql"))
    return con.sql(file.read_text(encoding="utf-8")).df()


# ---------- three loans with known answers ----------
@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    raw = tmp_path_factory.mktemp("raw")
    pd.DataFrame([["Germany", "DE", "Central Europe"]], columns=["country", "iso", "region"]).to_csv(raw / "countries.csv", index=False)
    row = lambda i, sector, country, amount: [i, "2024-01-15", country, sector, amount, 12, "6,00", 2.0, "A", "yes", 5, 1_000_000, 50, 3.0, 0]
    loans = [row(1, "Retail", "DE", 12000), row(2, "RETAIL", " de", 12000), row(2, "RETAIL", " de", 12000), row(3, "Health", "DE", 12000), row(99, "Retail", "DE", 1)]
    pd.DataFrame(loans, columns=["loan_id", "start_date", "country", "sector", "amount", "term_months", "interest_rate", "funding_rate", "grade", "collateral", "years_in_business", "annual_revenue",
                                 "debt_ratio", "interest_cover", "late_payments"]).to_csv(raw / "loans.csv", index=False)
    events = [[2, "2024-05-10", "2024-07-15", "", 0.5], [3, "", "", "2024-05-15", ""]]
    pd.DataFrame(events, columns=["loan_id", "first_30_days_late", "default_date", "early_repayment", "loss_share"]).to_csv(raw / "events.csv", index=False)
    c = duckdb.connect()
    return c, *build(c, raw)


def test_cleaning(tiny):
    con, checks, failed = tiny
    assert len(checks) == 12 and len(failed) == 0
    assert con.sql("SELECT count(*), max(interest_rate) FROM core.fact_loan").fetchall()[0] == (3, 6.0)          # double export and test entry are gone
    assert con.sql("SELECT list(sector ORDER BY sector) FROM core.dim_sector").fetchall()[0][0] == ["Health", "Retail"]


def test_balance_follows_the_instalments(tiny):
    rate, balance = 0.06 / 12, 12000
    payment = 12000 * rate / (1 - (1 + rate) ** -12)
    for _ in range(6):
        balance = balance * (1 + rate) - payment
    got = tiny[0].sql("SELECT balance_at_default, loss, default_month FROM core.fact_loan WHERE loan_id = 2").fetchall()[0]
    assert got == pytest.approx((balance, balance / 2, 6), abs=0.02)


def test_loans_leave_the_book(tiny):
    quarters = dict(tiny[0].sql("SELECT loan_id, count(*) FROM core.fact_balance GROUP BY 1").fetchall())
    assert quarters == {1: 4, 2: 2, 3: 1}                                                                     # full term, default in July, repaid in May
    assert tiny[0].sql("SELECT status FROM core.fact_balance WHERE loan_id = 2 ORDER BY quarter_end").fetchall() == [("On time",), ("Late",)]


def test_recalibration_changes_the_level_not_the_order():
    p, y = np.array([0.01, 0.02, 0.05, 0.10]), np.array([0, 0, 0, 1])
    q = recalibrate(p, y, p)
    assert q.mean() == pytest.approx(0.25, abs=1e-6) and (np.diff(q) > 0).all()


# ---------- the dashboard shows the same numbers as SQL ----------
def test_dashboard_cards(con):
    p, y = query(con, "q01").iloc[-1], query(con, "q11").set_index("year")
    assert CARDS["Lent out, EUR million"] == f"{p.balance_m}" and CARDS["At least 30 days late"] == f"{p.late_pct}%"
    assert CARDS["Defaulted in the year"] == f"{y.default_rate_pct[2025]}%" and CARDS["Losses, EUR million"] == f"{y.losses_m[2025]}" and CARDS["Profit, EUR million"] == f"{y.profit_m[2025]}"
    assert CARDS["Profit by year, EUR million"] == " ".join(f"{v:.1f}" for v in y.profit_m)
    assert CARDS["Income, EUR million"] == RESULTS["python"]["income"] and float(CARDS["Losses at twice the defaults, EUR million"]) == pytest.approx(2 * float(RESULTS["python"]["expected_loss"]), abs=0.11)


def test_result_of_the_year_adds_up_to_the_loans(con):
    per_loan = con.sql("SELECT sum(profit) / 1e6 FROM core.fact_result").fetchall()[0][0]
    assert query(con, "q11").profit_m.sum() == pytest.approx(per_loan, abs=0.3)


def test_gini_in_sql_matches_scikit_learn(con):
    g = query(con, "q09").set_index("information").gini
    assert f"{g['Current grade']:.0f}" == RESULTS["python"]["gini_grade"] and f"{g['New score']:.0f}" == RESULTS["python"]["gini_score"]


QUOTED = """book_m book_growth loans_now default_2021 default_2024 grade_a grade_e construction_before construction_after hospitality_before hospitality_after margin_construction margin_health loss_construction loss_health
largest10 warning_share late_default warning_days loss_secured loss_unsecured gini_grade gini_score gini_debt n_train n_test gini_boost lead lead_low lead_high caught20_grade caught20_score actual_2024 predicted_raw p_fit_fixed
r2_price underpriced margin_top loss_top profit_now profit_score10 profit_grade10 expected_loss income loss_1in1000 basel prob_loss_year""".split()


# ---------- all queries, the Power BI project and the README ----------
def test_saved_tables_are_up_to_date(con):
    files = sorted((ROOT / "sql" / "analysis").glob("*.sql"))
    assert len(files) == 11
    for file in files:
        saved = pd.read_csv(ROOT / "reports" / "tables" / f"{file.stem}.csv")
        fresh = con.sql(file.read_text(encoding="utf-8")).df()
        assert list(saved.columns) == list(fresh.columns) and len(saved) == len(fresh), file.stem
        for col in saved.select_dtypes("number"):
            assert saved[col].to_numpy(float) == pytest.approx(fresh[col].to_numpy(float), abs=0.02, nan_ok=True), f"{file.stem}: {col}"


def test_every_measure_in_the_report_exists():
    text = (MODEL / "tables" / "Key Measures.tmdl").read_text(encoding="utf-8")
    measures = {m.strip().strip("'").replace("''", "'") for m in re.findall(r"^\tmeasure (.+?) =", text, re.M)}
    used = set()

    def walk(node):
        if isinstance(node, dict):
            if "Measure" in node and isinstance(node["Measure"], dict) and "Property" in node["Measure"]:
                used.add(node["Measure"]["Property"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for file in REPORT.glob("pages/*/visuals/*/visual.json"):
        walk(json.loads(file.read_text(encoding="utf-8")))
    assert used and used <= measures, used - measures
    assert f"DAX-{len(measures)}%20measures" in README and f"{len(measures)} DAX measures" in README


def test_dax_examples_in_the_readme_exist():
    text = (MODEL / "tables" / "Key Measures.tmdl").read_text(encoding="utf-8")
    for block in re.findall(r"```dax\n(.+?)```", README, re.S):
        for name in re.findall(r"^(\w.+?) =$", block, re.M):
            assert re.search(rf"^\tmeasure '?{re.escape(name)}'? =", text, re.M), name


def test_readme_quotes_the_results():
    values = {**RESULTS["sql"], **RESULTS["python"]}
    missing = {k: values[k] for k in QUOTED if values[k] not in README}
    assert not missing, missing


def test_readme_links_to_existing_files():
    links = re.findall(r'\]\(([^)#\s]+)\)|src="([^"]+)"', README)
    local = [a or b for a, b in links if not (a or b).startswith(("http", "POWER_BI_LINK"))]
    assert [f for f in local if not (ROOT / f).exists()] == []
