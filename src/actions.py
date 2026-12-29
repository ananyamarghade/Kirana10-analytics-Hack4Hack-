RING_CAPTURE = 0.8
FEST_ORDER_LOSS = [0.0, 0.25, 0.5, 1.0]
FEST_BASE_LOSS = 0.25


def estimates(fact, tables, investigation):
    november = fact.loc[fact["month"] == 11]
    ring = november["customer_id"].isin(investigation["accounts"])
    fest = november.loc[(november["coupon_code"] == "FEST50") & ~ring]
    digital = fest["payment_method"].isin(["UPI", "card"])
    without = fest["cm"] + fest["discount"] * (1 - 0.018 * digital)
    fest_scenarios = {loss: (1 - loss) * without.sum() - fest["cm"].sum() for loss in FEST_ORDER_LOSS}
    ring_refunds = november.loc[ring, "refunds"].sum()
    spend = tables["marketing_spend"]
    influencer = spend.loc[(spend["channel"] == "influencer") & (spend["date"].dt.month == 11), "spend_inr"].sum()
    customers = tables["customers"]
    influencer_signups = int(((customers["acquisition_channel"] == "influencer") & (customers["signup_ist"].dt.month == 11)).sum())
    slow = november.loc[november["store_id"] == "B03"]
    benchmark = november.loc[november["store_id"] != "B03", "delivered_minutes"].mean()
    delivery = 1.5 * (slow["delivered_minutes"].mean() - benchmark) * len(slow)
    return {"fest_orders": len(fest), "fest_discount": fest["discount"].sum(), "fest_cm": fest["cm"].mean(), "fest_cm_without": without.mean(),
            "fest_scenarios": fest_scenarios, "fest": fest_scenarios[FEST_BASE_LOSS], "ring_refunds": ring_refunds, "ring": RING_CAPTURE * ring_refunds,
            "influencer": influencer, "influencer_signups": influencer_signups, "slow_orders": len(slow),
            "slow_minutes": slow["delivered_minutes"].mean(), "benchmark_minutes": benchmark, "delivery": delivery}
