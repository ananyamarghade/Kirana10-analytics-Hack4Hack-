import pandas as pd


def cac(spend, customers, start, end, cities=None, channels=None):
    end_time = pd.Timestamp(end) + pd.Timedelta(days=1)
    money = spend.loc[(spend["date"] >= start) & (spend["date"] < end_time)]
    people = customers.loc[(customers["signup_ist"] >= start) & (customers["signup_ist"] < end_time)]
    if cities:
        money, people = money.loc[money["city"].isin(cities)], people.loc[people["city"].isin(cities)]
    table = pd.DataFrame({"spend": money.groupby("channel")["spend_inr"].sum(),
                          "signups": people.groupby("acquisition_channel").size()}).dropna()
    if channels:
        table = table.loc[table.index.isin(channels)]
    table["cac"] = table["spend"] / table["signups"]
    return table.sort_values("cac").rename_axis("channel").reset_index()


def downstream_value(fact, customers, ring_accounts, days=60):
    cutoff = pd.Timestamp("2026-12-01") - pd.Timedelta(days=days)
    base = customers.loc[(customers["signup_ist"] >= "2026-04-01") & (customers["signup_ist"] < cutoff)]
    window = fact.loc[(fact["order_ist"] - fact["signup_ist"]) < pd.Timedelta(days=days)]
    per_customer = window.groupby("customer_id").agg(orders=("order_id", "size"), cm=("cm", "sum"))
    joined = base.set_index("customer_id").join(per_customer).fillna({"orders": 0, "cm": 0})
    joined["activated"] = joined["orders"] > 0
    joined["flagged"] = joined.index.isin(ring_accounts)
    return joined.groupby("acquisition_channel").agg(signups=("orders", "size"), activated=("activated", "mean"),
                                                     orders_per_signup=("orders", "mean"), cm_per_signup=("cm", "mean"),
                                                     flagged_accounts=("flagged", "sum")).reset_index()
