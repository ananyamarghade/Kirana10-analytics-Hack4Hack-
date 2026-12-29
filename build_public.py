import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
REPORTS = ROOT / "reports"
PUBLIC = ROOT / "public"


def read_csv(name: str) -> list[dict]:
    path = OUTPUTS / name
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    PUBLIC.mkdir(parents=True, exist_ok=True)
    datasets = {
        "answers": read_csv("answer_sheet.csv"),
        "monthly_metrics": read_csv("monthly_metrics.csv"),
        "margin_bridge": read_csv("margin_bridge.csv"),
        "validation": read_csv("validation_results.csv"),
        "a5_cohort": read_csv("a5_cohort.csv"),
        "a6_weekly_late": read_csv("a6_weekly_late.csv"),
        "city_conversion": read_csv("city_conversion.csv"),
        "october_cac": read_csv("october_cac.csv"),
        "rider_refund_rates": read_csv("rider_refund_rates.csv"),
        "store_monthly": read_csv("store_monthly.csv"),
        "data_quality": read_csv("data_quality_reconciliation.csv"),
    }
    (PUBLIC / "data.json").write_text(json.dumps(datasets, ensure_ascii=False), encoding="utf-8")
    shutil.copytree(REPORTS, PUBLIC / "reports", dirs_exist_ok=True)
    print(f"Built public/data.json ({len(datasets)} datasets) and copied reports/")


if __name__ == "__main__":
    main()
