import duckdb
import pandas as pd

from src.data_loading import RAW


def independent_answers():
    con = duckdb.connect()
    for name in ["orders", "customers", "refunds", "marketing_spend", "app_sessions_daily"]:
        path = (RAW / f"{name}.csv").as_posix().replace("'", "''")
        con.execute(f"create view raw_{name} as select distinct * from read_csv_auto('{path}', header=true)")
    con.execute("set timezone='UTC'")
    con.execute("""
        create table f as
        with o as (
            select *, cast(order_ts_utc as timestamp) + interval 330 minute as t,
                   case when gmv / items > 1000 then 100.0 else 1.0 end as unit
            from raw_orders
            where status = 'delivered' and customer_id not like 'QA%' and store_id <> 'S000'
        ), r as (select order_id, sum(amount_inr) as refund from raw_refunds group by 1)
        select o.order_id, customer_id, store_id, t, month(t) as m, coupon_code, gmv / unit as g,
               (gmv - discount + delivery_fee) / unit as nr,
               (gmv - discount + delivery_fee) / unit * (1 - case when payment_method in ('UPI', 'card') then 0.018 else 0 end)
               - 0.76 * gmv / unit - 32 - 1.5 * delivered_minutes - 6 - coalesce(refund, 0) as cm,
               delivered_minutes > promised_minutes + 5 as late
        from o left join r using (order_id)
    """)
    con.execute("""
        create table c as select *, cast(signup_ts_utc as timestamp) + interval 330 minute as s
        from raw_customers where customer_id not like 'QA%'
    """)
    con.execute("""
        create table first_order as
        select * from (
            select f.*, lead(t) over w as nt, row_number() over w as n from f
            window w as (partition by customer_id order by t, order_id)
        ) q join c using (customer_id)
        where n = 1 and s >= timestamp '2026-04-01'
    """)

    def one(query):
        return con.execute(query).fetchone()

    repeat = "coalesce(avg(case when nt <= t + interval 720 hour then 1.0 else 0 end), 0)"
    values = {"A1": one("select count(*) from f")[0], "A2": one("select sum(nr) from f where m = 10")[0]}
    values["A3_sep"], values["A3_nov"] = one("select avg(cm) filter (m = 9), avg(cm) filter (m = 11) from f")
    values["A4_size"], values["A4_repeat"] = one(f"select count(*), {repeat} from first_order where m = 7")
    for label, flag in [("A5_late", "true"), ("A5_ontime", "false")]:
        values[label] = one(f"select {repeat} from first_order where m between 4 and 8 and late = {flag}")[0]
    values["A6_store"] = one("select store_id from f where m = 11 group by 1 order by avg(late::int) desc limit 1")[0]
    values["A6_week"] = str(one(f"select min(w) from (select date_trunc('week', t) w from f where store_id = '{values['A6_store']}' group by 1 having avg(late::int) > 0.25)")[0])[:10]
    for version in ["4.9", "5.0"]:
        values[f"A8_{version}"] = one(f"select sum(orders_placed) / sum(sessions) from raw_app_sessions_daily where month(date_ist) >= 9 and month(date_ist) <= 11 and app_version = {version}")[0]
    values["A9_share"] = one("select avg((customer_id in (select customer_id from f where t < timestamp '2026-10-01'))::int) from f where coupon_code = 'FEST50'")[0]
    for channel in ["google_ads", "meta_ads", "referral", "influencer"]:
        values[f"A10_{channel}"] = one(f"""
            select (select sum(spend_inr) from raw_marketing_spend where channel = '{channel}' and month(date_ist) = 10)
                   / (select count(*) from c where acquisition_channel = '{channel}' and month(s) = 10)""")[0]
    return values


def compare(primary, independent):
    rows = []
    for key, value in independent.items():
        main = primary[key]
        passed = str(main) == str(value) if isinstance(value, str) else abs(float(main) - float(value)) <= 0.51 if key == "A2" else abs(float(main) - float(value)) < 0.006
        rows.append({"check": key, "pandas": main, "duckdb": value, "passed": bool(passed)})
    return pd.DataFrame(rows)
