import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import cohorts, marketing, metrics, refunds
from src.cleaning import clean
from src.data_loading import load_raw
from src.formatting import inr, pct
from src.margin_bridge import bridge
from src.transformations import build_fact

PALETTE = ["#1f4e79", "#9b3d2e", "#7a8798", "#b08d57", "#4f7360", "#5b4b73", "#2f7f8f"]


@st.cache_resource(show_spinner="Loading and validating data")
def load():
    tables = clean(load_raw())
    fact = build_fact(tables)
    del tables["all_orders"], tables["orders"]
    return tables, fact, refunds.investigate(tables, fact)


def chart(figure, money_axis=None):
    figure.update_layout(colorway=PALETTE, margin=dict(l=0, r=0, t=40, b=0), legend_title_text="")
    if money_axis:
        figure.update_yaxes(tickprefix="₹", title=money_axis)
    st.plotly_chart(figure, width="stretch")


def table(frame, money=(), share=()):
    shown = frame.copy()
    for column in money:
        shown[column] = shown[column].map(lambda v: inr(v, 2) if pd.notna(v) else "")
    for column in share:
        shown[column] = shown[column].map(lambda v: pct(v) if pd.notna(v) else "")
    st.dataframe(shown, hide_index=True, width="stretch")


def within(frame, column, start, end):
    return frame.loc[(frame[column] >= start) & (frame[column] < end + pd.Timedelta(days=1))]


st.set_page_config(page_title="Kirana10 performance", layout="wide")
try:
    tables, fact, investigation = load()
except (FileNotFoundError, ValueError) as error:
    st.error(str(error))
    st.stop()

sections = ["Executive overview", "Revenue and order trends", "Contribution margin", "City and store performance", "Delivery and late orders",
            "Refund investigation", "Customer cohorts and retention", "Marketing CAC", "App conversion"]
section = st.sidebar.radio("Section", sections)
period = st.sidebar.date_input("Order dates (IST)", (pd.Timestamp("2026-04-01"), pd.Timestamp("2026-11-30")),
                               min_value=pd.Timestamp("2026-04-01"), max_value=pd.Timestamp("2026-11-30"))
cities = st.sidebar.multiselect("City", sorted(tables["stores"]["city"].unique()))
channels = st.sidebar.multiselect("Acquisition channel", sorted(tables["customers"]["acquisition_channel"].unique()))
if len(period) != 2:
    st.info("Choose both a start and an end date.")
    st.stop()
start, end = map(pd.Timestamp, period)

view = within(fact, "order_ist", start, end)
if cities:
    view = view.loc[view["city"].isin(cities)]
if channels:
    view = view.loc[view["acquisition_channel"].isin(channels)]
st.title(section)
if view.empty:
    st.warning("No delivered orders match these filters.")
    st.stop()

monthly = metrics.summarise(view, "month")
monthly["month"] = monthly["month"].map(lambda m: pd.Timestamp(2026, m, 1).strftime("%b"))

if section == sections[0]:
    columns = st.columns(5)
    for column, (label, value) in zip(columns, [("Delivered orders", f"{len(view):,}"), ("GMV", inr(view["gmv"].sum())), ("Net revenue", inr(view["net_revenue"].sum())),
                                                 ("CM per order", inr(view["cm"].mean(), 2)), ("Late share", pct(view["late"].mean()))]):
        column.metric(label, value)
    chart(px.bar(monthly, x="month", y="cm", title="Contribution margin by month"), "Contribution margin")
    st.caption("Partial months reflect the selected dates. Contribution margin excludes marketing and fixed costs.")
elif section == sections[1]:
    chart(px.bar(monthly, x="month", y=["gmv", "net_revenue"], barmode="group", title="GMV and net revenue"), "Amount")
    chart(px.bar(monthly, x="month", y="orders", title="Delivered orders"))
    table(monthly[["month", "orders", "gmv", "net_revenue", "discount", "aov"]], money=["gmv", "net_revenue", "discount", "aov"])
elif section == sections[2]:
    chart(px.bar(monthly, x="month", y="cm_per_order", title="Contribution margin per order"), "Per order")
    if {9, 11} <= set(view["month"]):
        parts = bridge(view, investigation["accounts"])
        september, november = view.loc[view["month"] == 9, "cm"].mean(), view.loc[view["month"] == 11, "cm"].mean()
        figure = go.Figure(go.Waterfall(x=["September", *parts["component"], "November"], y=[september, *parts["impact_per_order"], november],
                                        measure=["absolute", *["relative"] * len(parts), "total"], increasing={"marker": {"color": PALETTE[0]}},
                                        decreasing={"marker": {"color": PALETTE[1]}}, totals={"marker": {"color": PALETTE[2]}}))
        figure.update_layout(title="September to November bridge, per order")
        chart(figure, "Per order")
        table(parts, money=["september", "november", "impact_per_order"])
    else:
        st.info("The bridge needs both September and November in the selected dates.")
elif section == sections[3]:
    for level in ["city", "store_id"]:
        summary = metrics.summarise(view, level).sort_values("cm_per_order")
        chart(px.bar(summary, x=level, y="cm_per_order", title=f"CM per order by {level.replace('_id', '')}"), "Per order")
    table(summary[["store_id", "orders", "gmv", "cm", "cm_per_order", "late_share"]], money=["gmv", "cm", "cm_per_order"], share=["late_share"])
elif section == sections[4]:
    weekly = view.groupby(["week", "store_id"])["late"].mean().mul(100).reset_index()
    stores = st.multiselect("Stores", sorted(weekly["store_id"].unique()), default=view.groupby("store_id")["late"].mean().nlargest(3).index.tolist())
    figure = px.line(weekly.loc[weekly["store_id"].isin(stores)], x="week", y="late", color="store_id", title="Weekly late share (%)", range_y=[0, 100])
    figure.add_hline(y=25, line_dash="dash", line_color=PALETTE[1])
    chart(figure)
    table(metrics.summarise(view, "store_id").sort_values("late_share", ascending=False)[["store_id", "orders", "minutes", "late_share"]].round(2), share=["late_share"])
elif section == sections[5]:
    ring = view.loc[view["customer_id"].isin(investigation["accounts"])]
    columns = st.columns(3)
    columns[0].metric("Flagged accounts with orders", f"{ring['customer_id'].nunique():,}")
    columns[1].metric("Refunded to flagged accounts", inr(ring["refunds"].sum()))
    columns[2].metric("Share of refunds", pct(ring["refunds"].sum() / view["refunds"].sum()) if view["refunds"].sum() else "No refunds")
    split = view.assign(group=view["customer_id"].isin(investigation["accounts"]).map({True: "Flagged accounts", False: "All other"}))
    chart(px.bar(split.groupby(["month", "group"])["refunds"].sum().reset_index(), x="month", y="refunds", color="group", title="Refunds by order month"), "Refunds")
    table(investigation["rider_table"].head(10), money=["refunded"], share=["rate"])
    st.caption("A flag marks a pattern for review. It does not establish wrongdoing. Rider rates cover all dates and cities.")
elif section == sections[6]:
    first = cohorts.first_orders(fact)
    first = first.loc[first["customer_id"].isin(view["customer_id"]) & (first["signup_ist"] >= "2026-04-01") & first["month"].le(10)]
    first = within(first, "order_ist", start, end)
    if first.empty:
        st.info("No eligible first-order cohort in this selection. Cohorts run from April to October.")
    else:
        retention = first.groupby("month")["repeat"].agg(["size", "mean"]).reset_index()
        chart(px.line(retention, x="month", y="mean", markers=True, title="30-day repeat rate by first-order month", range_y=[0, 1]))
        table(first.groupby("late")["repeat"].agg(["size", "mean"]).reset_index(), share=["mean"])
elif section == sections[7]:
    result = marketing.cac(tables["marketing_spend"], tables["customers"], start, end, cities, channels)
    chart(px.bar(result, x="channel", y="cac", title="Spend divided by signups in the selected period"), "CAC")
    table(result, money=["spend", "cac"])
else:
    sessions = within(tables["app_sessions_daily"], "date", start, end)
    if cities:
        sessions = sessions.loc[sessions["city"].isin(cities)]
    totals = sessions.groupby(["city", "app_version"])[["sessions", "orders_placed"]].sum().reset_index()
    totals["conversion"] = totals["orders_placed"] / totals["sessions"]
    pooled = sessions.groupby("app_version")[["sessions", "orders_placed"]].sum().reset_index()
    pooled["conversion"] = pooled["orders_placed"] / pooled["sessions"]
    chart(px.bar(totals, x="city", y="conversion", color="app_version", barmode="group", title="Conversion within each city").update_yaxes(tickformat=".0%"))
    table(pooled, share=["conversion"])
    st.caption("Pooled conversion mixes cities with different v5.0 exposure; compare within cities. The channel filter does not apply to app sessions.")
