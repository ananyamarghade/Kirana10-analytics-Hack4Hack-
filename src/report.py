import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.actions import estimates
from src.data_loading import OUTPUTS, REPORTS
from src.formatting import crore, inr, lakh, pct

INK, MUTED, RULE, ACCENT, ALERT = "#1c2127", "#5f6773", "#c9ced6", "#1f4e79", "#9b3d2e"
MONTHS = {4: "Apr", 5: "May", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov"}
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for name, file in [("Sans", "DejaVuSans.ttf"), ("Sans-Bold", "DejaVuSans-Bold.ttf"), ("Serif-Bold", "DejaVuSerif-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(name, FONTS / file))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold")
TITLE = ParagraphStyle("title", fontName="Serif-Bold", fontSize=17, leading=22, textColor=INK, spaceAfter=8)
HEAD = ParagraphStyle("head", fontName="Serif-Bold", fontSize=13, leading=17, textColor=INK, spaceBefore=4, spaceAfter=7)
BODY = ParagraphStyle("body", fontName="Sans", fontSize=8.8, leading=13, textColor=INK, spaceAfter=6)
NOTE = ParagraphStyle("note", parent=BODY, fontSize=7.6, leading=10.5, textColor=MUTED)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.8, leading=10, spaceAfter=0)


def p(text, style=BODY):
    return Paragraph(text, style)


def table(rows, widths):
    data = [[p(f"<b>{cell}</b>" if index == 0 else str(cell), CELL) for cell in row] for index, row in enumerate(rows)]
    block = Table(data, colWidths=[width * mm for width in widths], repeatRows=1, hAlign="LEFT")
    block.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.HexColor(INK)), ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor(RULE)),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]))
    return [block, Spacer(1, 8)]


def save(figure, name, width=174):
    path = REPORTS / "figures" / f"{name}.png"
    size = figure.get_size_inches()
    figure.tight_layout()
    figure.savefig(path, dpi=200)
    plt.close(figure)
    return Image(str(path), width=width * mm, height=width * mm * size[1] / size[0])


def axes(title, height=2.6):
    figure, axis = plt.subplots(figsize=(7, height))
    axis.set_title(title, loc="left", fontsize=9, color=INK)
    axis.spines[["top", "right"]].set_visible(False)
    axis.tick_params(labelsize=7.5)
    return figure, axis


def monthly_figure(monthly):
    figure, axis = axes("Clean delivered orders: GMV and contribution margin, ₹ lakh")
    labels = [MONTHS[m] for m in monthly["month"]]
    axis.bar(labels, monthly["gmv"] / 1e5, color="#aeb8c4", label="GMV")
    axis.bar(labels, monthly["cm"] / 1e5, color=ACCENT, label="Contribution margin")
    axis.axhline(0, color=INK, linewidth=0.7)
    axis.legend(frameon=False, fontsize=7.5)
    return save(figure, "monthly")


def waterfall(bridge, start, end):
    figure, axis = axes("Contribution margin per delivered order, September to November (₹)", 3.6)
    shown = bridge.loc[bridge["impact_per_order"].abs() > 0.001]
    short = {"Basket value (GMV less 76% COGS)": "Basket\nvalue", "FEST50 discounts": "FEST50", "Other discounts": "Other\ndiscounts",
             "Delivery fees": "Delivery\nfees", "Rider payout (delivery time)": "Rider\npayout", "Payment gateway": "Payment\ngateway",
             "Refunds: flagged accounts": "Flagged\nrefunds", "Refunds: all other": "Other\nrefunds"}
    running = start
    axis.bar("Sep", start, color="#6b7480")
    axis.text(0, start, f"{start:.2f}", ha="center", va="bottom", fontsize=7)
    for position, row in enumerate(shown.itertuples(), 1):
        value = row.impact_per_order
        axis.bar(short[row.component], value, bottom=running, color=ACCENT if value > 0 else ALERT)
        axis.text(position, max(running, running + value), f"{value:+.2f}", ha="center", va="bottom", fontsize=7)
        running += value
    axis.bar("Nov", end, color="#6b7480")
    axis.text(len(shown) + 1, end, f"{end:.2f}", ha="center", va="top", fontsize=7)
    axis.axhline(0, color=INK, linewidth=0.7)
    axis.set_ylim(min(start, end) * 1.2, max(start, end) + 18)
    return save(figure, "bridge")


def late_figure(weekly, store):
    figure, axis = axes(f"Weekly late-delivery share, store {store} (%)", 2.3)
    axis.plot(weekly.index, weekly["mean"] * 100, color=ACCENT)
    axis.axhline(25, color=ALERT, linewidth=0.8, linestyle="--")
    axis.set_ylim(0, 100)
    return save(figure, "late")


def footer(canvas, document):
    canvas.setFont("Sans", 7)
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.drawString(18 * mm, 10 * mm, "Kirana10  |  1 April to 30 November 2026, IST")
    canvas.drawRightString(192 * mm, 10 * mm, str(document.page))


def document(path, story):
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=17 * mm,
                      title=path.stem.replace("_", " ").title()).build(story, onFirstPage=footer, onLaterPages=footer)


def answers(r):
    q, inv, fest, a5, cac = r["primary"], r["investigation"], r["fest"], r["a5"], r["cac"]
    return [("A1", "Clean delivered orders, April to November", f"{q['A1']:,}"),
            ("A2", "October net revenue", inr(q["A2"])),
            ("A3", "Contribution margin per delivered order", f"September {inr(q['A3_sep'], 2)}; November {inr(q['A3_nov'], 2)}"),
            ("A4", "July first-order cohort, next order within 720 hours", f"Cohort {q['A4_size']:,}; repeat {pct(q['A4_repeat'])}"),
            ("A5", "30-day repeat by first-order lateness, April to August", f"Late {pct(q['A5_late'])} (n={int(a5.loc[True, 'size']):,}); on time {pct(q['A5_ontime'])} (n={int(a5.loc[False, 'size']):,}); gap {(q['A5_ontime'] - q['A5_late']) * 100:.2f} points"),
            ("A6", "Highest November late share; first week above 25%", f"Store {r['store']} ({pct(r['store_share'])}); week beginning {r['week']:%d %b %Y}"),
            ("A7", "Suspicious refund group", f"Riders {', '.join(inv['riders'])}; {len(inv['accounts'])} accounts; {inr(inv['total'], 2)} refunded in total, of which {inr(inv['via_riders'], 2)} on these riders' deliveries"),
            ("A8", "Conversion, September to November", f"v4.9 {pct(r['v49'])}; v5.0 {pct(r['v50'])}; session-weighted within-city difference {r['weighted'] * 100:+.2f} points. v5.0 performs better within cities."),
            ("A9", "FEST50 orders from existing customers; their average GMV", f"{pct(fest['share_existing'])}; Aug-Sep {inr(fest['aov_before'], 2)}; Oct-Nov {inr(fest['aov_after'], 2)} (existing customers who used FEST50)"),
            ("A10", "October CAC", "; ".join(f"{row.channel} {inr(row.cac, 2)}" for row in cac.itertuples()) + f". Cheapest {cac.iloc[0]['channel']}; most expensive {cac.iloc[-1]['channel']}.")]


def answer_sheet(r):
    story = [p("Kirana10 Analytics Challenge: Round 1 answer sheet", TITLE)]
    story += table([("No.", "Question", "Answer")] + answers(r), [11, 55, 108])
    story.append(p("Definitions: QA accounts, store S000, cancelled orders and exact duplicate rows are excluded. Pune paise-unit orders are divided by 100. Late means delivered minutes exceed promised minutes plus 5. A7 flags riders whose refunded-order rate exceeds three times the overall rate (minimum 200 orders), then accounts with at least three refunds on those riders' deliveries. A9 average GMV is per delivered order; for all pre-October customers, redeemers or not, it is " + f"{inr(r['fest']['all_existing_before'], 2)} and {inr(r['fest']['all_existing_after'], 2)}.", NOTE))
    document(REPORTS / "answer_sheet.pdf", story)


def board_report(r):
    fact, inv, q, quality, steps, monthly = r["fact"], r["investigation"], r["primary"], r["quality"], r["steps"], r["monthly"].set_index("month")
    act = estimates(fact, r["tables"], inv)
    bridge = r["bridge"].set_index("component")
    change = q["A3_nov"] - q["A3_sep"]
    fest_effect = bridge.loc["FEST50 discounts", "impact_per_order"]

    def step_gmv(label, month):
        return steps.loc[(steps["step"] == label) & (steps["month"] == month), "gmv"].iloc[0]

    april_raw, nov_raw = step_gmv("Raw rows, units converted", 4), step_gmv("Raw rows, units converted", 11)
    story = [p("Kirana10 board report", TITLE), p("Growth is real, but since October each order has lost money. The main cause is the FEST50 discount.", HEAD)]
    story += table([("Measure", "September", "November"), ("Clean delivered orders", f"{int(monthly.loc[9, 'orders']):,}", f"{int(monthly.loc[11, 'orders']):,}"),
                    ("GMV", crore(monthly.loc[9, "gmv"]), crore(monthly.loc[11, "gmv"])), ("Net revenue", crore(monthly.loc[9, "net_revenue"]), crore(monthly.loc[11, "net_revenue"])),
                    ("Contribution margin", lakh(monthly.loc[9, "cm"]), lakh(monthly.loc[11, "cm"])), ("CM per order", inr(q["A3_sep"], 2), inr(q["A3_nov"], 2))], [70, 45, 45])
    story.append(p(f"<b>Decisions requested.</b> End or redesign FEST50 if it is still running (base case {lakh(act['fest'])} a month). Hold refunds on the {len(inv['accounts'])} flagged accounts pending investigation ({lakh(act['ring'])}). Pause influencer spend until it shows payback ({lakh(act['influencer'])} of cash). Do not roll back app v5.0."))
    story.append(monthly_figure(r["monthly"]))
    story += [p("All rupee estimates use November as the monthly base. Contribution margin excludes marketing spend, rent, salaries and other fixed costs.", NOTE), PageBreak()]

    story += [p("1. Can we trust the dashboard?", HEAD), p(f"Not as reported. Summing every raw row, with Pune units converted, gives {crore(april_raw)} for April and {crore(nov_raw)} for November, matching the dashboard's ₹2.04 crore and ₹3.70 crore. This indicates that it includes duplicate, test and cancelled rows; the dashboard's own query was not supplied. Clean delivered GMV is {crore(monthly.loc[4, 'gmv'])} and {crore(monthly.loc[11, 'gmv'])}.")]
    rows = [("Reconciliation step", "Apr GMV", "Apr orders", "Nov GMV", "Nov orders")]
    previous = None
    for label in steps["step"].unique():
        cells = [label]
        current = {}
        for month in [4, 11]:
            line = steps.loc[(steps["step"] == label) & (steps["month"] == month)].iloc[0]
            current[month] = (line["gmv"], line["orders"])
            gmv = line["gmv"] if previous is None else line["gmv"] - previous[month][0]
            count = line["orders"] if previous is None else line["orders"] - previous[month][1]
            cells += [inr(gmv), f"{int(count):,}"]
        rows.append(tuple(cells))
        previous = current
    rows.append(("Clean delivered", inr(previous[4][0]), f"{int(previous[4][1]):,}", inr(previous[11][0]), f"{int(previous[11][1]):,}"))
    story += table(rows, [62, 29, 24, 29, 24])
    story += table([("Month", "Orders", "Clean GMV", "Net revenue", "CM")] + [(MONTHS[m], f"{int(row.orders):,}", crore(row.gmv), crore(row.net_revenue), lakh(row.cm)) for m, row in monthly.iterrows()], [20, 28, 40, 40, 40])
    unit = r["unit"]
    story.append(p(f"<b>POS units.</b> All three Pune stores record GMV, discount and delivery fee in paise from {quality['paise_start']:%d %B %Y} IST ({quality['paise_orders']:,} unique rows). Basket value per item jumps about 100 times, with no reversion afterwards. Left unconverted, November raw GMV would read {crore(unit.loc[11, 'as_exported'])} instead of {crore(unit.loc[11, 'gmv'])}. Refunds are already in rupees."))
    story.append(p(f"<b>Other findings.</b> Across the period there are {quality['duplicates']:,} duplicate order rows, {quality['qa_orders']:,} unique QA orders (of which {quality['s000_orders']:,} are at S000 and {quality['testfree']:,} use TESTFREE). {quality['pre_signup_orders']:,} delivered orders are timestamped before the customer's signup, by up to {quality['pre_signup_max_hours']:.1f} hours. They are retained, but signup capture should be fixed because it can affect cohort and CAC assignment. The {quality['over_refunds']} refunds exceeding the amount paid all belong to QA accounts."))
    story.append(p("<b>Data issues versus performance.</b> The items above change the reported level. The fall in margin remains after all of them are removed, so it is a business result."))
    story.append(PageBreak())

    story += [p("2. Why did contribution margin collapse?", HEAD), p(f"CM per order moved from {inr(q['A3_sep'], 2)} to {inr(q['A3_nov'], 2)}, a change of {inr(change, 2)}. FEST50 discount accounts for {inr(fest_effect, 2)}, or {pct(fest_effect / change, 1)} of it."), waterfall(r["bridge"], q["A3_sep"], q["A3_nov"])]
    story += table([("Component (per order)", "Sep", "Nov", "Impact")] + [(name, inr(row.september, 2), inr(row.november, 2), inr(row.impact_per_order, 2)) for name, row in bridge.iterrows()] + [("Total contribution margin", inr(q["A3_sep"], 2), inr(q["A3_nov"], 2), inr(change, 2))], [78, 30, 30, 30])
    story.append(p("<b>Method.</b> Each order's CM is a sum of line items. The change in mean CM is therefore exactly the sum of the changes in mean line items, with no residual or interaction term to allocate. Basket value is 24% of GMV (GMV less cost of goods). Gateway cost falls because net revenue falls. This is an accounting decomposition: it does not by itself show how customers would behave without FEST50.", NOTE))
    story.append(p(f"Average GMV fell from {inr(monthly.loc[9, 'aov'], 2)} to {inr(monthly.loc[11, 'aov'], 2)} and average delivery time rose from {monthly.loc[9, 'minutes']:.2f} to {monthly.loc[11, 'minutes']:.2f} minutes. Refunds are a large standing cost but were already present in September, so they do not explain the change."))
    story.append(PageBreak())

    used = fact.loc[fact["month"].isin([10, 11])]
    existing = set(fact.loc[fact["order_ist"] < "2026-10-01", "customer_id"])
    redeemers = set(used.loc[used["coupon_code"] == "FEST50", "customer_id"]) & existing

    def per_customer(group, months, column):
        rows = fact.loc[fact["customer_id"].isin(group) & fact["month"].isin(months)]
        return (len(rows) if column == "orders" else (rows[column].sum())) / len(group)

    story += [p("3. FEST50 and marketing", HEAD), p(f"FEST50 gives a discount of up to ₹150 on baskets from ₹{fact.loc[fact['coupon_code'] == 'FEST50', 'gmv'].min():.0f}. {pct(q['A9_share'])} of its orders came from customers who had already ordered before October; the remaining {pct(1 - q['A9_share'])} came from others.")]
    groups = []
    for name, group in [("Existing customers who redeemed", redeemers), ("All pre-October customers", existing)]:
        groups += [(f"{name}: orders per customer", f"{per_customer(group, [8, 9], 'orders'):.2f}", f"{per_customer(group, [10, 11], 'orders'):.2f}"),
                   (f"{name}: net revenue per customer", inr(per_customer(group, [8, 9], "net_revenue"), 2), inr(per_customer(group, [10, 11], "net_revenue"), 2)),
                   (f"{name}: CM per customer", inr(per_customer(group, [8, 9], "cm"), 2), inr(per_customer(group, [10, 11], "cm"), 2))]
    story += table([("Two-month comparison", "Aug-Sep", "Oct-Nov")] + groups, [96, 36, 36])
    intensity = fact.groupby("month").apply(lambda g: g["discount"].sum() / g["gmv"].sum(), include_groups=False)
    repeat = r["fest_repeat"]
    story.append(p(f"Discounts rose from {pct(intensity[9])} of GMV in September to {pct(intensity[11])} in November. Redeemers ordered more often but brought less net revenue and negative margin, which points to subsidised demand. Redeemers selected themselves into the offer, and the wider pre-October base ordered less. There is no holdout group, so incrementality cannot be measured causally."))
    story.append(p(f"<b>Repeat.</b> October first-time customers who used FEST50 on that order repeated at {pct(repeat.loc[True, 'mean'])} (n={int(repeat.loc[True, 'size'])}), against {pct(repeat.loc[False, 'mean'])} (n={int(repeat.loc[False, 'size']):,}) for others. The group is small and had to meet the basket minimum, so this is not proof that the offer improves retention."))
    story.append(p("<b>Marketing: October CAC and 60-day value</b>"))
    value = r["value"].set_index("acquisition_channel")
    story += table([("Channel", "Oct spend", "Signups", "CAC", "60-day CM per signup", "Flagged accounts")] + [(row.channel, lakh(row.spend), f"{int(row.signups):,}", inr(row.cac, 2), inr(value.loc[row.channel, "cm_per_signup"], 2), int(value.loc[row.channel, "flagged_accounts"])) for row in r["cac"].itertuples()], [32, 30, 22, 26, 36, 28])
    story.append(p(f"60-day value covers signups from 1 April to 1 October. Referral is cheapest to acquire, but it also contains the most flagged accounts, which pull its value to {inr(value.loc['referral', 'cm_per_signup'], 2)}. Influencer is the most expensive channel and has negative early margin (only {int(value.loc['influencer', 'signups'])} mature signups, so treat with caution). Low CAC is not payback: most channels show little or no margin in 60 days. WELCOME100 discounts are also a cost of acquisition that CAC omits."))
    story.append(PageBreak())

    conversion = r["city_conversion"]
    story += [p("4. Is app v5.0 responsible?", HEAD), p(f"<b>Verdict: no evidence that v5.0 lowers conversion. Do not roll it back.</b> Pooled conversion is {pct(r['v50'])} for v5.0 and {pct(r['v49'])} for v4.9, but v5.0 is higher in all {len(conversion)} cities. The session-weighted within-city difference is {r['weighted'] * 100:+.2f} points.")]
    story += table([("City", "Sessions", "v5.0 share", "v4.9", "v5.0", "Difference")] + [(row.city, f"{int(row.sessions):,}", pct(row.share_v50, 1), pct(row.v49), pct(row.v50), f"{row.difference * 100:+.2f} pts") for row in conversion.itertuples()], [34, 34, 28, 24, 24, 30])
    story.append(p("This is Simpson's paradox. v5.0 carries most sessions in Jaipur, Lucknow and Pune, which convert far less than the large cities under either version. Pooling therefore compares different city mixes. The within-city comparison controls for city but not for device, user type or timing within the period. For a causal estimate, randomise version exposure within each city."))
    story += [p("Delivery operations", HEAD), late_figure(r["weekly"], r["store"])]
    others = fact.loc[fact["store_id"] != r["store"]]
    first = r["a5"]
    story.append(p(f"Store {r['store']} had {pct(r['store_share'])} of November deliveries late, against {pct(others.loc[others['month'] == 11, 'late'].mean())} elsewhere, and first exceeded 25% in the week of {r['week']:%d %B}. Late first orders are associated with lower 30-day repeat: {pct(first.loc[True, 'mean'])} against {pct(first.loc[False, 'mean'])}. The stores file shows current picker numbers only, so a staffing shortage is a hypothesis to test with shift data."))
    story.append(PageBreak())

    rider = inv["rider_table"].loc[inv["rider_table"]["flagged"]]
    customers = inv["customers"]
    ring_months = inv["ring"].groupby("month")["amount_inr"].agg(["size", "sum"])
    all_refunds = fact.groupby("month")["refunds"].sum()
    city_cm = fact.loc[fact["month"] == 11].assign(flag=lambda d: d["customer_id"].isin(inv["accounts"])).query("city == 'Hyderabad'")
    story += [p("5. Are Hyderabad refunds noise?", HEAD), p(f"No. A small, linked group of {len(inv['accounts'])} accounts received {inr(inv['total'])}, {pct(inv['share'], 1)} of all refunds on clean delivered orders.")]
    story += table([("Rider", "Deliveries", "Refunded orders", "Rate", "Refunded")] + [(row.rider_id, f"{row.orders:,}", f"{int(row.refunded_orders):,}", pct(row.rate, 1), inr(row.refunded)) for row in rider.itertuples()], [32, 32, 36, 26, 36])
    story.append(p(f"<b>Confirmed in the data.</b> All flagged riders deliver from Hyderabad stores H02 and H03. All flagged accounts are Hyderabad accounts, in {len(inv['pincodes'])} pincodes, sharing {inv['devices']} device IDs. Their refunded-order rate is {pct(inv['ring_rate'], 1)}, against {pct(inv['other_rate'], 1)} for everyone else. All {inv['count']:,} of their refunds cite item_missing. Accounts were selected on refund links to the four riders, not on city, pincode or device."))
    story += table([("Month", "Flagged refunds", "Count", "Share of month's refunds")] + [(MONTHS[m], inr(row["sum"]), int(row["size"]), pct(row["sum"] / all_refunds[m], 1)) for m, row in ring_months.iterrows()], [30, 45, 30, 55])
    story.append(p(f"<b>Sensitivity.</b> The account rule needs at least three refunds on flagged riders. No account has between three and eight such refunds, so any threshold from three to nine returns the same group. {inv['background_on_riders']} refunds by other accounts on these riders' orders are not counted."))
    story.append(p(f"<b>Financial impact.</b> Flagged refunds cost {inr(ring_months.loc[11, 'sum'])} in November, {inr(bridge.loc['Refunds: flagged accounts', 'november'], 2).lstrip('-')} per delivered order company-wide. Hyderabad November CM per order is {inr(city_cm['cm'].mean(), 2)} including these accounts and {inr(city_cm.loc[~city_cm['flag'], 'cm'].mean(), 2)} without them."))
    story.append(p("<b>Hypotheses, not proven.</b> Collusion between riders and account holders, one person running several accounts, and false missing-item claims would explain the pattern. So could a picking or handover fault, although that fits poorly with its concentration in a few devices. Confirm with handover photos, weighing records, rider shift data and payment identifiers before acting against individuals."))
    story.append(PageBreak())

    scenarios = act["fest_scenarios"]
    story += [p("6. The next 90 days", HEAD)]
    plans = [("1. Stop FEST50 in its current form; test any replacement against a 10% holdout", "Growth and Finance", lakh(act["fest"]) + " CM", f"November, excluding flagged accounts: {act['fest_orders']:,} orders at {inr(act['fest_cm'], 2)} CM. Without discount (after gateway) {inr(act['fest_cm_without'], 2)}. Assume 25% of orders are lost.", "Weekly CM per order; incremental orders", "Holdout versus exposed, by city", "Week 1 stop; weeks 2-8 test", "Medium: order loss is assumed"),
             ("2. Manual review for flagged accounts; photo and weight proof at H02 and H03 handover", "Risk and Hyderabad Operations", lakh(act["ring"]) + " CM", f"November flagged refunds {inr(act['ring_refunds'])} x 80% assumed prevention", "Refunded-order rate by rider and account", "Pre/post against other Hyderabad stores", "Week 1 holds; weeks 2-4 controls", "Medium-high on exposure; capture assumed"),
             ("3. Pause influencer spend; restart only with a capped, tracked test", "Marketing", lakh(act["influencer"]) + " cash", f"November influencer spend; {act['influencer_signups']} signups lost if none arrive otherwise. Not part of CM.", "CAC and 60-day CM per signup", "Signup cohorts by tracked code", "Week 1; review day 60", "Medium"),
             (f"4. Diagnose {r['store']}: picking time, shift cover, travel radius; add capacity where shown", "Store Operations", lakh(act["delivery"]) + " before added cost", f"1.5 x ({act['slow_minutes']:.2f} - {act['benchmark_minutes']:.2f}) minutes x {act['slow_orders']:,} orders", "Late share; 30-day repeat", "Weekly against similar stores", "Weeks 1-2 diagnose; 3-10 fix", "Low-medium: cost of fix unknown"),
             ("5. Rebuild the dashboard on these definitions; fix POS units and signup timestamps", "Data and Engineering", "No direct saving", "Removes reporting overstatement", "Reconciliation gap; failed checks", "Daily automated validation", "Weeks 1-4", "High")]
    for title, owner, impact, calculation, kpi, measure, timing, confidence in plans:
        story.append(p(f"<b>{title}</b>"))
        story += table([("Owner", owner), ("Monthly impact", impact), ("Calculation", calculation), ("KPI and measurement", f"{kpi}. {measure}."), ("Timeline", timing), ("Confidence", confidence)], [30, 144])
    story.append(p("FEST50 sensitivity by share of orders lost: " + "; ".join(f"{loss:.0%}: {lakh(value)}" for loss, value in scenarios.items()) + ". The CM estimate excludes any effect on future retention. Cash and CM impacts are shown separately and should not be added without Finance agreement."))
    document(REPORTS / "board_report.pdf", story)


def build_reports(results):
    answer_sheet(results)
    board_report(results)
    with open(OUTPUTS / "answer_sheet.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["question", "description", "answer"])
        writer.writerows(answers(results))
