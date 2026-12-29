import pandas as pd

SUMMARY = {"orders": ("order_id", "size"), "gmv": ("gmv", "sum"), "net_revenue": ("net_revenue", "sum"), "discount": ("discount", "sum"),
           "refunds": ("refunds", "sum"), "cm": ("cm", "sum"), "cm_per_order": ("cm", "mean"), "aov": ("gmv", "mean"),
           "minutes": ("delivered_minutes", "mean"), "late_share": ("late", "mean")}


def summarise(fact, by):
    return fact.groupby(by).agg(**SUMMARY).reset_index()


def a1_orders(fact):
    return int(len(fact))


def a2_october_revenue(fact):
    return round(fact.loc[fact["month"] == 10, "net_revenue"].sum())


def a3_cm_per_order(fact):
    means = fact.groupby("month")["cm"].mean()
    return round(means[9], 2), round(means[11], 2)


def worst_late_store(fact):
    november = fact.loc[fact["month"] == 11].groupby("store_id")["late"].mean().sort_values(ascending=False)
    store = november.index[0]
    weekly = fact.loc[fact["store_id"] == store].groupby("week")["late"].agg(["size", "mean"])
    return store, november.iloc[0], weekly.loc[weekly["mean"] > 0.25].index.min(), weekly


def conversion(sessions, by):
    window = sessions.loc[sessions["date"].dt.month.isin([9, 10, 11])]
    totals = window.groupby(by + ["app_version"])[["sessions", "orders_placed"]].sum()
    totals["conversion"] = totals["orders_placed"] / totals["sessions"]
    return totals


def a8_conversion(sessions):
    overall = conversion(sessions, [])["conversion"]
    city = conversion(sessions, ["city"]).unstack("app_version")
    table = pd.DataFrame({"sessions": city["sessions"].sum(axis=1), "v49": city["conversion"]["4.9"], "v50": city["conversion"]["5.0"],
                          "share_v50": city["sessions"]["5.0"] / city["sessions"].sum(axis=1)})
    table["difference"] = table["v50"] - table["v49"]
    both = table.dropna(subset=["difference"])
    weighted = (both["difference"] * both["sessions"]).sum() / both["sessions"].sum()
    return overall["4.9"], overall["5.0"], weighted, table.reset_index()


def a9_fest(fact):
    existing = set(fact.loc[fact["order_ist"] < "2026-10-01", "customer_id"])
    fest = fact.loc[fact["coupon_code"] == "FEST50"]
    users = set(fest["customer_id"]) & existing
    share = fest["customer_id"].isin(existing).mean()

    def period_aov(members, months):
        return fact.loc[fact["customer_id"].isin(members) & fact["month"].isin(months), "gmv"].mean()

    return {"share_existing": share, "aov_before": period_aov(users, [8, 9]), "aov_after": period_aov(users, [10, 11]),
            "users": len(users), "all_existing_before": period_aov(existing, [8, 9]), "all_existing_after": period_aov(existing, [10, 11])}
