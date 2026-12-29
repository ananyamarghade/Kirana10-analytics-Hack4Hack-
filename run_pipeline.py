from src.analysis import run
from src.data_loading import OUTPUTS, PROCESSED, REPORTS
from src.report import build_reports


def main():
    for folder in [OUTPUTS, PROCESSED, REPORTS / "figures"]:
        folder.mkdir(parents=True, exist_ok=True)
    results = run()
    build_reports(results)
    failed = results["checks"].loc[~results["checks"]["passed"]]
    if len(failed):
        raise SystemExit(f"Validation failed:\n{failed.to_string(index=False)}")
    print(f"Completed with {len(results['checks'])} checks passed")


if __name__ == "__main__":
    main()
