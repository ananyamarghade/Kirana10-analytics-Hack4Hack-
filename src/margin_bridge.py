import pandas as pd


def components(fact, ring_accounts):
    ring = fact["customer_id"].isin(ring_accounts)
    fest = fact["coupon_code"] == "FEST50"
    return pd.DataFrame({
        "month": fact["month"],
        "Basket value (GMV less 76% COGS)": fact["gmv"] - fact["cogs"],
        "FEST50 discounts": -fact["discount"].where(fest, 0),
        "Other discounts": -fact["discount"].where(~fest, 0),
        "Delivery fees": fact["delivery_fee"],
        "Rider payout (delivery time)": -fact["rider_payout"],
        "Packaging": -fact["packaging"],
        "Payment gateway": -fact["gateway"],
        "Refunds: flagged accounts": -fact["refunds"].where(ring, 0),
        "Refunds: all other": -fact["refunds"].where(~ring, 0),
    })


def bridge(fact, ring_accounts, start=9, end=11):
    means = components(fact, ring_accounts).groupby("month").mean()
    table = pd.DataFrame({"component": means.columns, "september": means.loc[start].values, "november": means.loc[end].values})
    table["impact_per_order"] = table["november"] - table["september"]
    change = fact.loc[fact["month"] == end, "cm"].mean() - fact.loc[fact["month"] == start, "cm"].mean()
    if abs(table["impact_per_order"].sum() - change) > 1e-6:
        raise ValueError("Margin bridge does not reconcile")
    return table
