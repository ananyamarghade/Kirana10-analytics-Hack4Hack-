from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
REPORTS = ROOT / "reports"
TABLES = ["orders", "customers", "refunds", "stores", "marketing_spend", "app_sessions_daily"]


def load_raw():
    missing = [name for name in TABLES if not (RAW / f"{name}.csv").exists()]
    if missing:
        raise FileNotFoundError(f"Place these CSV files in {RAW}: {', '.join(missing)}")
    return {name: pd.read_csv(RAW / f"{name}.csv", dtype={"app_version": str}) for name in TABLES}
