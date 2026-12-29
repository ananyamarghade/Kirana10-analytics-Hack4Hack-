import pandas as pd

WINDOW = pd.Timedelta(hours=720)


def first_orders(fact):
    ordered = fact.sort_values(["customer_id", "order_ist", "order_id"]).copy()
    ordered["next_ist"] = ordered.groupby("customer_id")["order_ist"].shift(-1)
    first = ordered.drop_duplicates("customer_id").copy()
    first["repeat"] = (first["next_ist"] - first["order_ist"]) <= WINDOW
    return first


def eligible(fact, months):
    first = first_orders(fact)
    return first.loc[(first["signup_ist"] >= "2026-04-01") & first["month"].isin(months)]


def a4_july(fact):
    cohort = eligible(fact, [7])
    return len(cohort), cohort["repeat"].mean()


def a5_late_repeat(fact):
    return eligible(fact, [4, 5, 6, 7, 8]).groupby("late")["repeat"].agg(["size", "sum", "mean"])


def monthly_retention(fact):
    cohort = eligible(fact, [4, 5, 6, 7, 8, 9, 10])
    return cohort.groupby("month")["repeat"].agg(["size", "mean"]).reset_index()


def fest_first_order_repeat(fact):
    cohort = eligible(fact, [10])
    return cohort.groupby(cohort["coupon_code"].eq("FEST50").rename("first_order_fest50"))["repeat"].agg(["size", "mean"])
