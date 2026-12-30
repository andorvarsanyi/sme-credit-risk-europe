"""Run the SQL queries, save one CSV per query and draw the charts."""
import sys
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from credit import style as s
from credit.results import save_results

minus = lambda x: x.replace("-", "−")


def run_queries():
    con = duckdb.connect(str(ROOT / "data" / "model.duckdb"), read_only=True)
    out = ROOT / "reports" / "tables"
    out.mkdir(parents=True, exist_ok=True)
    tables = {}
    for file in sorted((ROOT / "sql" / "analysis").glob("*.sql")):
        df = con.sql(file.read_text(encoding="utf-8")).df()
        df.to_csv(out / f"{file.stem}.csv", index=False)
        tables[file.stem[:3]] = df
    curve = con.sql("""WITH y AS (SELECT start_year, min(months_observed) AS seen, count(*) AS n FROM core.fact_loan GROUP BY 1)
                       SELECT y.start_year, m, 100 * count(l.loan_id) / any_value(n) AS pct FROM y CROSS JOIN range(0, 49) t(m)
                       LEFT JOIN core.fact_loan l ON l.start_year = y.start_year AND l.default_month <= m WHERE m <= seen GROUP BY ALL ORDER BY 1, 2""").df()
    return tables, curve


def portfolio(t):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), width_ratios=[1.4, 1]); x = np.arange(len(t))
    axes[0].fill_between(x, t.balance_m, color=s.PALE); axes[0].plot(x, t.balance_m, color=s.BLUE, lw=3); axes[0].text(len(t) - 1, t.balance_m.iloc[-1] + 25, f"{t.balance_m.iloc[-1]:,.0f}", ha="right", fontweight="bold")
    axes[0].set_title("Money lent out, EUR million", loc="left", fontsize=11, color=s.MUTED); axes[0].set_ylim(0, 1080)
    axes[1].plot(x[3:], t.late_pct[3:], color=s.RED, lw=2.5); axes[1].set_ylim(0, 2.4); axes[1].set_title("Share of it that is at least 30 days late, %", loc="left", fontsize=11, color=s.MUTED)
    for ax in axes: ax.set_xticks(range(3, len(t), 4), [q[:4] for q in t.quarter[3::4]])
    s.title(fig, "The loan book grew more slowly and got riskier", "End of quarter, 2019 to 2025", top=0.78)
    s.save(fig, "fig01_portfolio")


def vintages(c):
    fig, ax = plt.subplots(figsize=(11, 5)); col = {2019: s.LIGHT, 2020: "#CBD3E1", 2021: s.SKY, 2022: s.BLUE, 2023: s.RED, 2024: s.AMBER}
    for y, colour in col.items():
        d = c[c.start_year == y]; ax.plot(d.m, d.pct, color=colour, lw=3 if y >= 2022 else 2.2); ax.text(d.m.iloc[-1] + 0.5, d.pct.iloc[-1], str(y), va="center", color=colour if y >= 2021 else s.MUTED, fontweight="bold")
    ax.set_xticks(range(0, 49, 6)); ax.set_xlim(0, 51); ax.set_ylim(0); ax.set_xlabel("Months since the loan started"); ax.yaxis.set_major_formatter("{x:.0f}%")
    s.title(fig, "Loans started since 2022 default faster", "Share of loans defaulted, by start year. Each line stops where the youngest loan of the year stops.", top=0.85)
    s.save(fig, "fig02_vintages")


def grades(t):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4)); x = np.arange(5)
    axes[0].bar(x, t.default_12m_pct, color=s.BLUE, width=0.6); axes[1].bar(x - 0.2, t.default_clean_history_pct, 0.38, color=s.SKY, label="No late payments before"); axes[1].bar(x + 0.2, t.default_two_or_more_late_pct, 0.38, color=s.RED, label="Two or more late payments")
    for i in range(5):
        axes[0].text(i, t.default_12m_pct[i] + 0.12, f"{t.default_12m_pct[i]:.1f}%", ha="center", fontweight="bold"); axes[1].text(i - 0.2, t.default_clean_history_pct[i] + 0.3, f"{t.default_clean_history_pct[i]:.0f}%", ha="center", color=s.MUTED)
        axes[1].text(i + 0.2, t.default_two_or_more_late_pct[i] + 0.3, f"{t.default_two_or_more_late_pct[i]:.0f}%", ha="center", fontweight="bold")
    for ax in axes: ax.set_xticks(x, t.grade); ax.set_yticks([]); ax.grid(False)
    axes[0].set_title("Default within 12 months", loc="left", fontsize=11, color=s.MUTED); axes[1].set_title("The same, by payment history", loc="left", fontsize=11, color=s.MUTED); axes[1].legend(loc="upper left"); axes[1].set_ylim(0, 23)
    s.title(fig, "The grade works, but it ignores late payments", "Loans of 2019 to 2024 by grade when the loan started", top=0.78)
    s.save(fig, "fig03_grades")


def sectors(t):
    d = t.sort_values("change_points"); y = np.arange(len(d)); fig, ax = plt.subplots(figsize=(11, 4.8))
    for i, r in enumerate(d.itertuples()):
        c = s.RED if r.z_score > 1.96 else s.GREY; ax.plot([r.default_before_pct, r.default_after_pct], [i, i], color=c, lw=4, alpha=0.35, solid_capstyle="round"); ax.scatter(r.default_before_pct, i, s=60, color=s.GREY, zorder=3); ax.scatter(r.default_after_pct, i, s=100, color=c, zorder=3)
        ax.text(max(r.default_after_pct, r.default_before_pct) + 0.2, i, f"{r.default_after_pct:.1f}%", va="center", fontweight="bold")
    ax.set_yticks(y, d.sector); ax.set_xlim(0, 8.6); ax.xaxis.set_major_formatter("{x:.0f}%"); ax.grid(axis="x"); ax.grid(axis="y", visible=False); ax.set_xlabel("Default within 12 months")
    s.title(fig, "Construction and hospitality were hit hardest", "Grey: loans started before July 2021. Coloured: loans started July 2022 to 2024. Red: more than chance can explain.", top=0.84)
    s.save(fig, "fig04_sectors")


def paid(t):
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), width_ratios=[1, 1.5])
    for ax, view in zip(axes, ("Grade", "Sector")):
        d = t[t["view"] == view]; d = d.sort_values("profit_pct") if view == "Sector" else d.iloc[::-1]; y = np.arange(len(d))
        ax.barh(y, d.running_cost_pct, color=s.LIGHT, height=0.62, label="Running cost"); ax.barh(y, d.loss_pct, left=d.running_cost_pct, color="#F0868A", height=0.62, label="Losses")
        ax.scatter(d.margin_pct, y, color=s.NAVY, s=70, zorder=3, label="Interest margin")
        for i, r in enumerate(d.itertuples()): ax.text(max(r.margin_pct, r.running_cost_pct + r.loss_pct) + (0.3 if view == "Grade" else 0.12), i, minus(f"{r.profit_pct:+.1f}%").replace("−0.0", "0.0"), va="center", fontweight="bold", color=s.RED if r.profit_pct < 0.05 else s.INK)
        ax.set_yticks(y, d.name); ax.set_xlim(0, 7.6 if view == "Grade" else 4); ax.grid(False); ax.set_xticks([]); ax.set_title(f"By {view.lower()}", loc="left", fontsize=11, color=s.MUTED)
    fig.subplots_adjust(wspace=0.32); axes[1].legend(loc="lower center", bbox_to_anchor=(0.2, -0.17), ncol=3)
    s.title(fig, "The price follows the grade, but not the sector", "% of the balance per year, loans of 2019 to 2024 so far. The number is what is left.", top=0.8)
    s.save(fig, "fig05_paid_for_risk")


def concentration(t):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for ax, view in zip(axes, ("Sector", "Country")):
        d = t[t["view"] == view].iloc[::-1]; y = np.arange(len(d)); ax.barh(y, d.share_pct, color=[s.BLUE if v >= d.share_pct.nlargest(3).min() else s.SKY for v in d.share_pct], height=0.65); ax.set_yticks(y, d.name); ax.set_xticks([]); ax.grid(False)
        for i, v in enumerate(d.share_pct): ax.text(v + 0.3, i, f"{v:.0f}%", va="center")
        ax.set_title(f"By {view.lower()}: spread like {d.as_many_equal_groups.iloc[0]:.0f} equal groups", loc="left", fontsize=11, color=s.MUTED)
    fig.subplots_adjust(wspace=0.35)
    big = t[t["view"] == "Loan size"].share_pct.iloc[0]
    s.title(fig, f"Well spread over sectors, but the largest 10% of loans hold {big:.0f}%", "Share of the loan book on 31 December 2025", top=0.8)
    s.save(fig, "fig06_concentration")


def warning(t, m):
    r = t.iloc[0]; fig, axes = plt.subplots(1, 2, figsize=(12, 3.9)); vals = [(r.defaults_with_warning_pct, "of defaults show a late\npayment first"), (r.late_that_default_pct, "of late loans\nend in default")]
    for ax, (v, lab) in zip(axes, vals):
        ax.barh([0], [100], color=s.LIGHT, height=0.35); ax.barh([0], [v], color=s.BLUE, height=0.35); ax.text(0, 0.42, f"{v:.0f}%", fontsize=26, fontweight="bold"); ax.text(24, 0.42, lab, color=s.MUTED); ax.set_ylim(-0.4, 1); ax.axis("off")
    s.title(fig, f"A late payment is a warning about {r.median_days_of_warning / 30:.0f} months ahead", "Loans with a first payment 30 days late, 2019 to June 2025", top=0.8)
    s.save(fig, "fig07_early_warning")


def security(t):
    d = t[t.security != "All"]; fig, ax = plt.subplots(figsize=(11, 3.4)); y = np.arange(2)
    ax.barh(y, d.owed_m, color=s.PALE, height=0.6, label="Owed at default"); ax.barh(y, d.lost_m, color=s.RED, height=0.34, label="Lost")
    for i, r in enumerate(d.itertuples()): ax.text(r.owed_m + 1, i, f"{r.loss_share_pct:.0f}% lost", va="center", fontweight="bold")
    ax.set_yticks(y, d.security); ax.set_xticks([]); ax.grid(False); ax.legend(loc="upper right"); ax.set_xlim(0, 118)
    s.title(fig, "Security halves the loss when a loan defaults", "EUR million, all defaults 2019 to 2025", top=0.76)
    s.save(fig, "fig08_security")


def power(t):
    d = t.iloc[::-1]; fig, ax = plt.subplots(figsize=(11, 4.4)); y = np.arange(len(d))
    ax.barh(y, d.gini, color=[s.BLUE if n == "New score" else s.RED if n == "Current grade" else s.SKY for n in d.information], height=0.62)
    for i, v in enumerate(d.gini): ax.text(v + 0.6, i, f"{v:.0f}", va="center", fontweight="bold")
    ax.set_yticks(y, d.information); ax.set_xticks([]); ax.grid(False)
    s.title(fig, "The debt ratio alone sorts loans better than the grade", "Gini coefficient on loans of 2023 and 2024 (0: no better than chance, 100: perfect)", top=0.84)
    s.save(fig, "fig09_grade_power")


def main():
    s.apply()
    t, curve = run_queries()
    portfolio(t["q01"]); vintages(curve); grades(t["q03"]); sectors(t["q04"]); paid(t["q06"]); concentration(t["q05"]); warning(t["q07"], None); security(t["q08"]); power(t["q09"])
    p, v, g, sec = t["q01"], t["q02"].set_index("start_year"), t["q03"].set_index("grade"), t["q04"].set_index("sector")
    r, w, se, gi = t["q06"].set_index("name"), t["q07"].iloc[0], t["q08"].set_index("security"), t["q09"].set_index("information").gini
    c = t["q05"]
    save_results("sql", {
        "book_m": f"{p.balance_m.iloc[-1]:.0f}", "book_growth": f"{p.growth_vs_last_year_pct.iloc[-1]:.1f}%", "loans_now": f"{p.loans.iloc[-1]:,.0f}",
        "default_2021": f"{v.month_12_pct[2021]:.1f}%", "default_2024": f"{v.month_12_pct[2024]:.1f}%",
        "grade_a": f"{g.default_12m_pct['A']:.1f}%", "grade_e": f"{g.default_12m_pct['E']:.1f}%",
        "construction_before": f"{sec.default_before_pct['Construction']:.1f}%", "construction_after": f"{sec.default_after_pct['Construction']:.1f}%",
        "hospitality_before": f"{sec.default_before_pct['Hospitality']:.1f}%", "hospitality_after": f"{sec.default_after_pct['Hospitality']:.1f}%",
        "profit_construction_m": minus(f"{r.profit_m['Construction']:.1f}"), "profit_hospitality_m": minus(f"{r.profit_m['Hospitality']:.1f}"), "profit_all_m": f"{r.profit_m['All loans']:.1f}",
        "margin_construction": f"{r.margin_pct['Construction']:.2f}%", "margin_health": f"{r.margin_pct['Health']:.2f}%", "loss_construction": f"{r.loss_pct['Construction']:.2f}%", "loss_health": f"{r.loss_pct['Health']:.2f}%",
        "largest10": f"{c[c['view'] == 'Loan size'].share_pct.iloc[0]:.0f}%", "warning_share": f"{w.defaults_with_warning_pct:.0f}%", "late_default": f"{w.late_that_default_pct:.0f}%", "warning_days": f"{w.median_days_of_warning:.0f}",
        "loss_secured": f"{se.loss_share_pct['Secured']:.0f}%", "loss_unsecured": f"{se.loss_share_pct['Unsecured']:.0f}%", "gini_grade": f"{gi['Current grade']:.0f}", "gini_score": f"{gi['New score']:.0f}", "gini_debt": f"{gi['Debt ratio']:.0f}",
    })
    print("11 queries and 9 charts written to reports/")


if __name__ == "__main__":
    main()
