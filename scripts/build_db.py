"""Raw files -> staging -> star schema -> quality checks -> scorecard -> tables for Power BI."""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from credit.scorecard import add_scores


def build(con, raw=ROOT / "data" / "raw"):
    """Run staging and model on an open connection and return the failed quality checks."""
    for name in ("01_staging.sql", "02_model.sql"):
        con.execute((ROOT / "sql" / name).read_text(encoding="utf-8").replace("{raw}", Path(raw).as_posix()))
    checks = con.sql((ROOT / "sql" / "03_data_quality.sql").read_text(encoding="utf-8")).df()
    return checks, checks[checks.bad_rows != 0]


def main():
    db = ROOT / "data" / "model.duckdb"
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    checks, failed = build(con)
    if len(failed):
        sys.exit("Data quality checks failed:\n" + failed.to_string(index=False))
    add_scores(con)
    out = ROOT / "data" / "model"
    out.mkdir(parents=True, exist_ok=True)
    con.execute((ROOT / "sql" / "04_export.sql").read_text(encoding="utf-8").replace("{out}", out.as_posix()))
    con.close()
    print(f"{len(checks)} quality checks passed. Tables for Power BI: {out}")


if __name__ == "__main__":
    main()
