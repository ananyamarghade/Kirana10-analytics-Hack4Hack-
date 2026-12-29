import pandas as pd

from src import cohorts, marketing, metrics, refunds, validation
from src.cleaning import clean
from src.data_loading import OUTPUTS, PROCESSED, load_raw
from src.margin_bridge import bridge
from src.transformations import build_fact


def reconstruction(raw, tables):
    orders = raw["orders"].copy()
    paise = orders["gmv"] / orders["items"] > 1000
    orders["as_exported"] = orders["gmv"]
    orders["gmv"] = orders["gmv"].where(~paise, orders["gmv"] / 100)
    orders["month"] = (pd.to_datetime(orders["order_ts_utc"], utc=True).dt.tz_convert("Asia/Kolkata")).dt.month
    steps = []
    current = orders
    steps.append(("Raw rows, units converted", current))
    for label, rule in [("Less exact duplicates", lambda f: ~f.duplicated()),
                        ("Less QA accounts, excluding S000", lambda f: ~(f["customer_id"].str.startswith("QA") & (f["store_id"] != "S000"))),
                        ("Less store S000", lambda f: f["store_id"] != "S000"),
                        ("Less cancelled orders", lambda f: f["status"] == "delivered")]:
        current = current.loc[rule(current)]
        steps.append((label, current))
    rows = [{"step": label, "month": month, "orders": len(part), "gmv": part["gmv"].sum()}
            for label, frame in steps for month, part in frame.groupby("month")]
    unit = orders.groupby("month")[["as_exported", "gmv"]].sum()
    return pd.DataFrame(rows), unit


def run():
    raw = load_raw()
    tables = clean(raw)
    fact = build_fact(tables)
    investigation = refunds.investigate(tables, fact)
    store, store_share, week, weekly = metrics.worst_late_store(fact)
    v49, v50, weighted, city_conversion = metrics.a8_conversion(tables["app_sessions_daily"])
    fest = metrics.a9_fest(fact)
    cac = marketing.cac(tables["marketing_spend"], tables["customers"], "2026-10-01", "2026-10-31")
    a3 = metrics.a3_cm_per_order(fact)
    a4 = cohorts.a4_july(fact)
    a5 = cohorts.a5_late_repeat(fact)
    primary = {"A1": metrics.a1_orders(fact), "A2": metrics.a2_october_revenue(fact), "A3_sep": a3[0], "A3_nov": a3[1],
               "A4_size": a4[0], "A4_repeat": a4[1], "A5_late": a5.loc[True, "mean"], "A5_ontime": a5.loc[False, "mean"],
               "A6_store": store, "A6_week": str(week.date()), "A8_4.9": v49, "A8_5.0": v50, "A9_share": fest["share_existing"],
               **{f"A10_{row.channel}": row.cac for row in cac.itertuples()}}
    checks = validation.compare(primary, validation.independent_answers())
    structural = {"order ids unique after join": fact["order_id"].is_unique,
                  "refunds not double counted": abs(fact["refunds"].sum() - tables["refunds"].loc[tables["refunds"]["order_id"].isin(fact["order_id"]), "amount_inr"].sum()) < 0.01,
                  "monthly totals reconcile": abs(metrics.summarise(fact, "month")["net_revenue"].sum() - fact["net_revenue"].sum()) < 0.01,
                  "no unmatched stores or customers": fact[["city", "signup_ist"]].notna().all().all(),
                  "IST window respected": fact["order_ist"].between("2026-04-01", "2026-11-30 23:59:59").all()}
    checks = pd.concat([checks, pd.DataFrame([{"check": key, "passed": bool(value)} for key, value in structural.items()])])
    steps, unit = reconstruction(raw, tables)
    refund_join = tables["refunds"].merge(tables["all_orders"][["order_id", "customer_id", "gmv", "discount", "delivery_fee"]], on="order_id")
    over = refund_join["amount_inr"] > refund_join["gmv"] - refund_join["discount"] + refund_join["delivery_fee"] + 0.01
    signups = fact["order_ist"] < fact["signup_ist"]
    quality = {"duplicates": int(raw["orders"].duplicated().sum()),
               "qa_orders": int(tables["all_orders"]["customer_id"].str.startswith("QA").sum()),
               "s000_orders": int((tables["all_orders"]["store_id"] == "S000").sum()),
               "testfree": int((tables["all_orders"]["coupon_code"] == "TESTFREE").sum()),
               "paise_orders": int(tables["all_orders"]["was_paise"].sum()),
               "paise_start": tables["all_orders"].loc[tables["all_orders"]["was_paise"], "order_ist"].min(),
               "pre_signup_orders": int(signups.sum()),
               "pre_signup_max_hours": ((fact.loc[signups, "signup_ist"] - fact.loc[signups, "order_ist"]).dt.total_seconds() / 3600).max(),
               "over_refunds": int(over.sum()), "over_refunds_real": int((over & ~refund_join["customer_id"].str.startswith("QA")).sum()),
               "cancelled": int((tables["orders"]["status"] == "cancelled").sum())}
    monthly = metrics.summarise(fact, "month")
    margin = bridge(fact, investigation["accounts"])
    store_month = metrics.summarise(fact, ["store_id", "month"])
    monthly.to_csv(OUTPUTS / "monthly_metrics.csv", index=False)
    checks.to_csv(OUTPUTS / "validation_results.csv", index=False)
    margin.to_csv(OUTPUTS / "margin_bridge.csv", index=False)
    refunds.account_evidence(investigation, fact).to_csv(OUTPUTS / "suspicious_refund_analysis.csv", index=False)
    investigation["rider_table"].to_csv(OUTPUTS / "rider_refund_rates.csv", index=False)
    city_conversion.to_csv(OUTPUTS / "city_conversion.csv", index=False)
    steps.to_csv(OUTPUTS / "data_quality_reconciliation.csv", index=False)
    store_month.to_csv(OUTPUTS / "store_monthly.csv", index=False)
    weekly.to_csv(OUTPUTS / "a6_weekly_late.csv")
    a5.to_csv(OUTPUTS / "a5_cohort.csv")
    cac.to_csv(OUTPUTS / "october_cac.csv", index=False)
    fact.to_csv(PROCESSED / "delivered_orders.csv", index=False)
    return {"raw": raw, "tables": tables, "fact": fact, "investigation": investigation, "primary": primary, "checks": checks,
            "store": store, "store_share": store_share, "week": week, "weekly": weekly, "a4": a4, "a5": a5, "v49": v49, "v50": v50,
            "weighted": weighted, "city_conversion": city_conversion, "fest": fest, "cac": cac, "monthly": monthly, "bridge": margin,
            "store_month": store_month, "steps": steps, "unit": unit, "quality": quality,
            "value": marketing.downstream_value(fact, tables["customers"], investigation["accounts"]),
            "fest_repeat": cohorts.fest_first_order_repeat(fact)}
