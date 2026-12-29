MIN_RIDER_ORDERS = 200
RIDER_RATE_MULTIPLE = 3
MIN_FLAGGED_REFUNDS = 3


def joined(tables, fact):
    columns = ["order_id", "customer_id", "rider_id", "store_id", "city", "payment_method", "order_ist", "month", "net_revenue"]
    return tables["refunds"].merge(fact[columns], on="order_id", how="inner", validate="many_to_one")


def rider_table(tables, fact):
    frame = fact.assign(refunded=fact["refunds"] > 0)
    table = frame.groupby("rider_id").agg(orders=("order_id", "size"), refunded_orders=("refunded", "sum"), refunded=("refunds", "sum"))
    table["rate"] = table["refunded_orders"] / table["orders"]
    baseline = frame["refunded"].mean()
    table["flagged"] = (table["orders"] >= MIN_RIDER_ORDERS) & (table["rate"] > RIDER_RATE_MULTIPLE * baseline)
    return table.sort_values("rate", ascending=False).reset_index(), baseline


def investigate(tables, fact):
    riders, baseline = rider_table(tables, fact)
    flagged = sorted(riders.loc[riders["flagged"], "rider_id"])
    refunds = joined(tables, fact)
    linked = refunds.loc[refunds["rider_id"].isin(flagged)].groupby("customer_id").size()
    accounts = sorted(linked[linked >= MIN_FLAGGED_REFUNDS].index)
    ring = refunds.loc[refunds["customer_id"].isin(accounts)]
    ring_orders = fact.loc[fact["customer_id"].isin(accounts)]
    others = fact.loc[~fact["customer_id"].isin(accounts)]
    customers = tables["customers"].loc[tables["customers"]["customer_id"].isin(accounts)]
    return {"riders": flagged, "rider_table": riders, "baseline": baseline, "accounts": accounts, "ring": ring,
            "total": ring["amount_inr"].sum(), "count": len(ring), "via_riders": ring.loc[ring["rider_id"].isin(flagged), "amount_inr"].sum(),
            "share": ring["amount_inr"].sum() / refunds["amount_inr"].sum(), "ring_rate": (ring_orders["refunds"] > 0).mean(),
            "other_rate": (others["refunds"] > 0).mean(), "customers": customers, "devices": customers["device_id"].nunique(),
            "pincodes": customers["pincode"].value_counts(), "cities": customers["city"].value_counts(),
            "stores": ring["store_id"].value_counts(), "reasons": ring["reason"].value_counts(),
            "link_distribution": linked.value_counts().sort_index(),
            "background_on_riders": refunds.loc[refunds["rider_id"].isin(flagged) & ~refunds["customer_id"].isin(accounts)].shape[0]}


def account_evidence(result, fact):
    orders = fact.loc[fact["customer_id"].isin(result["accounts"])].groupby("customer_id").size().rename("delivered_orders")
    table = result["ring"].groupby("customer_id").agg(refunds=("refund_id", "size"), refunded_inr=("amount_inr", "sum"),
                                                      riders=("rider_id", "nunique"), stores=("store_id", "nunique")).join(orders)
    return table.join(result["customers"].set_index("customer_id")[["city", "pincode", "device_id", "acquisition_channel"]]).reset_index()
