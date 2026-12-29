import numpy as np

COGS_RATE = 0.76
RIDER_BASE = 32
RIDER_PER_MINUTE = 1.5
PACKAGING = 6
GATEWAY_RATE = 0.018
LATE_GRACE = 5


def build_fact(tables):
    orders = tables["orders"]
    fact = orders.loc[orders["status"] == "delivered"].copy()
    refunds = tables["refunds"].groupby("order_id")["amount_inr"].sum()
    fact["refunds"] = fact["order_id"].map(refunds).fillna(0)
    fact["net_revenue"] = fact["gmv"] - fact["discount"] + fact["delivery_fee"]
    fact["cogs"] = COGS_RATE * fact["gmv"]
    fact["rider_payout"] = RIDER_BASE + RIDER_PER_MINUTE * fact["delivered_minutes"]
    fact["packaging"] = PACKAGING
    fact["gateway"] = np.where(fact["payment_method"].isin(["UPI", "card"]), GATEWAY_RATE * fact["net_revenue"], 0)
    fact["cm"] = fact["net_revenue"] - fact[["cogs", "rider_payout", "packaging", "gateway", "refunds"]].sum(axis=1)
    fact["late"] = fact["delivered_minutes"] > fact["promised_minutes"] + LATE_GRACE
    fact["month"] = fact["order_ist"].dt.month
    fact["week"] = fact["order_ist"].dt.normalize() - np.array(fact["order_ist"].dt.weekday, dtype="timedelta64[D]")
    fact = fact.merge(tables["stores"][["store_id", "city"]], on="store_id", how="left", validate="many_to_one")
    return fact.merge(tables["customers"][["customer_id", "signup_ist", "acquisition_channel"]], on="customer_id", how="left", validate="many_to_one")
