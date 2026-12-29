# Kirana10 Analytics — Why Contribution Margin Turned Negative Despite Order Growth

> **Hack4Hack Submission | Kirana10 Analytics Challenge (Round 1)**  
> An end-to-end, DuckDB-verified analytics pipeline, boardroom PDF report generator, and interactive Streamlit dashboard diagnosing unit economics, refund anomalies, delivery SLAs, and marketing efficiency across **473,660** delivered orders (April–November 2026 IST).

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/Verified%20with-DuckDB%202.0-FFF000?logo=duckdb&logoColor=black)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-3.0-150458?logo=pandas&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?logo=pytest&logoColor=white)

---

## Executive Summary

Between April and November 2026, Kirana10 nearly doubled monthly delivered order volume (**45,572** in April to **89,033** in November), yet **contribution margin per order collapsed from +₹18.13 in September to -₹69.92 in November**.

This repository builds a single, audited source of truth from raw transactional logs, independently cross-validates every metric in **DuckDB SQL** against **Pandas**, and delivers:
- **Automated Board Report & Answer Sheet** (`reports/board_report.pdf`, `reports/answer_sheet.pdf`)
- **Interactive 9-Section Executive Dashboard** (`dashboard/app.py`)
- **Reproducible Validation & Output Tables** (`outputs/*.csv`)

---

## Key Findings

1. **`FEST50` Drove the Margin Collapse (-₹83.40/order impact)**  
   From September to November, contribution margin per order fell by **₹88.05** (`₹18.13` → `-₹69.92`). In the per-order margin bridge, `FEST50` discounts alone account for **-₹83.40/order**, compounded by **-₹8.26/order** in lower basket value (GMV less 76% COGS). Moreover, **67.31%** of `FEST50` orders came from *existing* customers whose average GMV dropped from **₹432.09** (Aug–Sep) to **₹388.13** (Oct–Nov).

2. **Coordinated Refund Ring Identified (₹20.64L Total Refunded)**  
   Network analysis flagged **4 riders** (`RD1598`, `RD6214`, `RD8567`, `RD9255`) and **126 linked Hyderabad accounts** with **₹20,64,098.22** in total refunds—of which **₹17,33,666.22** occurred on deliveries fulfilled by those four riders.

3. **Simpson's Paradox in App v5.0 Conversion**  
   Pooled conversion makes `v4.9` (**10.23%**) appear superior to `v5.0` (**7.73%**). Adjusting for city mix reveals `v5.0` actually outperforms `v4.9` within cities by **+0.73 percentage points** (session-weighted within-city difference).

4. **Store `B03` SLA Failure & Retention Penalty**  
   Late deliveries directly erode retention: April–August first-time customers who received a late order had a **58.52%** 30-day repeat rate (`n=1,179`) versus **71.75%** (`n=31,553`) for on-time orders—a **13.22 percentage point gap**. Store `B03` reached **68.60%** late share in November, first breaching 25% in the week beginning **07 Sep 2026**.

5. **32× Spread in October Customer Acquisition Cost (CAC)**  
   `referral` (**₹115.74**), `meta_ads` (**₹181.06**), and `google_ads` (**₹224.82**) scale efficiently, whereas `influencer` (**₹3,711.42**) is over 32× more expensive than referrals.

---

## Architecture & Data Hygiene

```text
data/raw/*.csv
   │
   ▼
src/cleaning.py          ──► Deduplication, QA & S000 exclusion, Pune paise→INR fix, UTC→IST
   │
   ▼
src/transformations.py   ──► Pre-aggregated refunds join + unified delivered-order fact table
   │
   ├──► src/analysis.py + src/validation.py (22 Pandas vs. DuckDB SQL & invariant checks)
   │        └──► outputs/*.csv
   ├──► src/report.py + src/actions.py (90-day recovery sizing & ReportLab PDFs)
   │        └──► reports/board_report.pdf, reports/answer_sheet.pdf, reports/figures/*.png
   └──► dashboard/app.py (9-section interactive Streamlit & Plotly app)
```

### Data Cleaning & Integrity Rules
- **Deduplication**: Exact duplicate rows are removed; conflicting duplicate IDs halt the pipeline.
- **Scope Filtering**: Excludes `QA*` accounts, test store `S000`, and cancelled orders (for delivered-order metrics).
- **Unit Normalization**: Automatically converts Pune paise-denominated orders (amount per item > 1,000) to rupees and fails loudly if the anomaly appears elsewhere or reverts.
- **Timezones & Joins**: Converts UTC timestamps to `Asia/Kolkata` (IST, Monday-start weeks) and aggregates refunds per order *before* joining to prevent double counting.
- **Dual-Engine Verification**: `run_pipeline.py` executes **22 checks** (`outputs/validation_results.csv`), reconciling Pandas outputs against independent DuckDB SQL queries and 5 structural invariants.

---

## Challenge Answer Sheet (A1–A10)

| No. | Metric / Question | Verified Answer |
|---|---|---|
| **A1** | Clean delivered orders, April to November | **473,660** |
| **A2** | October net revenue | **₹2,44,41,777** |
| **A3** | Contribution margin per delivered order | September **₹18.13**; November **-₹69.92** |
| **A4** | July first-order cohort, next order within 720 hours | Cohort **7,297**; repeat **71.50%** |
| **A5** | 30-day repeat by first-order lateness, April to August | Late **58.52%** (`n=1,179`); on time **71.75%** (`n=31,553`); gap **13.22 points** |
| **A6** | Highest November late share; first week above 25% | Store **B03 (68.60%)**; week beginning **07 Sep 2026** |
| **A7** | Suspicious refund group | Riders **RD1598, RD6214, RD8567, RD9255**; **126 accounts**; **₹20,64,098.22** refunded total (**₹17,33,666.22** on these riders' deliveries) |
| **A8** | Conversion, September to November | `v4.9` **10.23%**; `v5.0` **7.73%**; session-weighted within-city difference **+0.73 points** (`v5.0` performs better within cities) |
| **A9** | `FEST50` orders from existing customers; their average GMV | **67.31%**; Aug–Sep **₹432.09**; Oct–Nov **₹388.13** |
| **A10** | October CAC by channel | `referral` **₹115.74**; `meta_ads` **₹181.06**; `google_ads` **₹224.82**; `influencer` **₹3,711.42** |

---

## Project Structure

```text
├── run_pipeline.py          # End-to-end runner: cleaning, analysis, DuckDB validation, PDF reports
├── requirements.txt         # Pinned dependencies (duckdb, pandas, streamlit, plotly, reportlab, pytest)
├── pytest.ini               # Pytest configuration
├── dashboard/
│   └── app.py               # 9-section interactive Streamlit dashboard
├── src/
│   ├── data_loading.py      # Raw CSV loader & path definitions
│   ├── cleaning.py          # Deduplication, QA/S000 filtering, paise→INR, IST conversion
│   ├── transformations.py   # Fact table assembly
│   ├── metrics.py           # Core KPIs, late-store tracking, A8 conversion, A9 FEST50
│   ├── margin_bridge.py     # Exact per-order September→November margin bridge
│   ├── cohorts.py           # 720h & 30-day repeat cohort analysis
│   ├── refunds.py           # Rider-account refund ring investigation
│   ├── marketing.py         # Channel CAC computation
│   ├── actions.py           # 90-day recovery & scenario sizing
│   ├── validation.py        # Independent DuckDB SQL verification
│   ├── formatting.py        # INR & percentage formatting helpers
│   ├── analysis.py          # Pipeline orchestrator & CSV exporter
│   └── report.py            # Matplotlib charts & ReportLab PDF builder
├── tests/
│   └── test_pipeline.py     # Automated pipeline & validation test suite
├── outputs/                 # Generated CSV tables (answer_sheet, margin_bridge, validation_results, etc.)
├── reports/                 # Generated PDFs (board_report.pdf, answer_sheet.pdf) & figures/
└── data/raw/                # Place the 6 source CSVs here (excluded from git)
```

---

## Quickstart

### 1. Setup & Data
Place the six raw CSV files (`orders`, `customers`, `refunds`, `stores`, `marketing_spend`, `app_sessions_daily`) into `data/raw/` (raw data is gitignored).

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Run the Full Pipeline & Validation
Generates all tables in `outputs/`, charts in `reports/figures/`, and PDFs in `reports/`, then asserts all 22 DuckDB & structural checks pass:

```bash
python run_pipeline.py
```

### 3. Run the Test Suite
```bash
pytest -q
```

### 4. Launch the Interactive Dashboard
Explore all 9 sections (Executive Overview, Revenue & Orders, Contribution Margin Waterfall, City/Store Performance, Delivery SLAs, Refund Investigation, Cohorts, Marketing CAC, and App Conversion) with date, city, and channel filters:

```bash
streamlit run dashboard/app.py
```
