import pandas as pd

PAISE_PER_ITEM_THRESHOLD = 1000
MONEY = ["gmv", "discount", "delivery_fee"]


def to_ist(series):
    return pd.to_datetime(series, utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)


def normalise_units(orders):
    frame = orders.copy()
    frame["was_paise"] = frame["gmv"] / frame["items"] > PAISE_PER_ITEM_THRESHOLD
    outside = frame.loc[frame["was_paise"] & ~frame["store_id"].str.startswith("P")]
    if len(outside):
        raise ValueError("Unit anomaly found outside Pune stores")
    for store, group in frame.loc[frame["store_id"].str.startswith("P")].groupby("store_id"):
        if group["was_paise"].any():
            first = group.loc[group["was_paise"], "order_ts_utc"].min()
            if (~group.loc[group["order_ts_utc"] >= first, "was_paise"]).any():
                raise ValueError(f"{store} mixes units after its conversion time")
    frame.loc[frame["was_paise"], MONEY] = frame.loc[frame["was_paise"], MONEY] / 100
    return frame


def clean(raw):
    tables = {name: table.drop_duplicates().reset_index(drop=True) for name, table in raw.items()}
    for name, key in [("orders", "order_id"), ("customers", "customer_id"), ("refunds", "refund_id")]:
        if tables[name][key].duplicated().any():
            raise ValueError(f"Conflicting duplicate {key} values in {name}")
    orders = normalise_units(tables["orders"])
    orders["order_ist"] = to_ist(orders["order_ts_utc"])
    keep = ~orders["customer_id"].str.startswith("QA") & (orders["store_id"] != "S000")
    tables["all_orders"] = orders
    tables["orders"] = orders.loc[keep].reset_index(drop=True)
    customers = tables["customers"]
    customers = customers.loc[~customers["customer_id"].str.startswith("QA")].copy()
    customers["signup_ist"] = to_ist(customers["signup_ts_utc"])
    tables["customers"] = customers
    refunds = tables["refunds"].copy()
    refunds["refund_ist"] = to_ist(refunds["refund_ts_utc"])
    tables["refunds"] = refunds
    for name in ["marketing_spend", "app_sessions_daily"]:
        tables[name]["date"] = pd.to_datetime(tables[name]["date_ist"])
    return tables
