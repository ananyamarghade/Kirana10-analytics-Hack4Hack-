# Kirana10 Analytics Challenge, Round 1

## Business problem
Kirana10 is growing, but contribution margin per order turned negative. This project tests the reported figures, explains the fall and sets 90-day actions for April to November 2026 (IST).

## Dataset
Put the six CSV files in `data/raw/`: orders, customers, refunds, stores, marketing_spend, app_sessions_daily. They are not committed.

## Cleaning
- Remove exact duplicate rows; stop if conflicting duplicate IDs remain.
- Exclude QA accounts, store S000 and, for delivered-order metrics, cancelled orders.
- Convert Pune paise-unit orders (amount per item above 1,000) to rupees. The pipeline fails if the pattern appears elsewhere or reverts.
- Convert UTC timestamps to IST; weeks start on Monday.
- Sum refunds per order before joining, and count them in the order's month.
- Orders timestamped before signup are retained and reported.

## Approach
One cleaned order table feeds the report, answer sheet and dashboard. Core answers are rebuilt independently in DuckDB SQL (`outputs/validation_results.csv`). The margin bridge compares mean line items, so it adds up exactly. The dashboard's query was not supplied; its figures are reconciled from raw totals.

## Answers
| No. | Question | Answer |
|---|---|---|
| A1 | Clean delivered orders, April to November | 473,660 |
| A2 | October net revenue | ₹2,44,41,777 |
| A3 | Contribution margin per delivered order | September ₹18.13; November -₹69.92 |
| A4 | July first-order cohort, next order within 720 hours | Cohort 7,297; repeat 71.50% |
| A5 | 30-day repeat by first-order lateness, April to August | Late 58.52% (n=1,179); on time 71.75% (n=31,553); gap 13.22 points |
| A6 | Highest November late share; first week above 25% | Store B03 (68.60%); week beginning 07 Sep 2026 |
| A7 | Suspicious refund group | Riders RD1598, RD6214, RD8567, RD9255; 126 accounts; ₹20,64,098.22 refunded in total, of which ₹17,33,666.22 on these riders' deliveries |
| A8 | Conversion, September to November | v4.9 10.23%; v5.0 7.73%; session-weighted within-city difference +0.73 points. v5.0 performs better within cities. |
| A9 | FEST50 orders from existing customers; their average GMV | 67.31%; Aug-Sep ₹432.09; Oct-Nov ₹388.13 (existing customers who used FEST50) |
| A10 | October CAC | referral ₹115.74; meta_ads ₹181.06; google_ads ₹224.82; influencer ₹3,711.42. Cheapest referral; most expensive influencer. |

## Key findings
- FEST50 is the main cause of the September to November fall in margin per order.
- 126 linked Hyderabad accounts and four riders form a refund pattern that needs investigation.
- v5.0 converts better within every city; the pooled figure is distorted by city mix.
- Store B03 has had a late-delivery problem since the week of 7 September.

## Reproduce
```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py
pytest -q
```
Reports are written to `reports/`, tables to `outputs/`.

## Dashboard
```
streamlit run dashboard/app.py
```
