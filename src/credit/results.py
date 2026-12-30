"""Numbers quoted in the README are written to reports/results.json, so that a test can compare the two."""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "reports" / "results.json"


def save_results(section, values):
    data = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    data[section] = values
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
