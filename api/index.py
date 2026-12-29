from http.server import BaseHTTPRequestHandler
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read_csv(relative_path: str) -> list[dict]:
    path = ROOT / relative_path
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        payload = {
            "project": "Kirana10 Analytics — Hack4Hack",
            "status": "ok",
            "answers": _read_csv("outputs/answer_sheet.csv"),
            "monthly_metrics": _read_csv("outputs/monthly_metrics.csv"),
            "margin_bridge": _read_csv("outputs/margin_bridge.csv"),
            "validation": _read_csv("outputs/validation_results.csv"),
            "a5_cohort": _read_csv("outputs/a5_cohort.csv"),
            "a6_weekly_late": _read_csv("outputs/a6_weekly_late.csv"),
            "city_conversion": _read_csv("outputs/city_conversion.csv"),
            "october_cac": _read_csv("outputs/october_cac.csv"),
            "rider_refund_rates": _read_csv("outputs/rider_refund_rates.csv"),
            "store_monthly": _read_csv("outputs/store_monthly.csv"),
            "data_quality": _read_csv("outputs/data_quality_reconciliation.csv"),
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "public, max-age=300")
        self.end_headers()
        self.wfile.write(body)
