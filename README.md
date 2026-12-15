# Commercial Performance Intelligence Dashboard

**End-to-end Commercial BI project: 1 million+ raw retail transactions → a reconciled KPI model → SQL analysis → a 5-page Power BI dashboard → management recommendations, plus a free live web dashboard.**

**▶ Live dashboard:** [analystuttam.github.io/commercial-performance-intelligence](https://analystuttam.github.io/commercial-performance-intelligence/) (served by GitHub Pages from [`docs/index.html`](docs/index.html))

![Python](https://img.shields.io/badge/Python-pandas-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-MySQL%208-4479A1?logo=mysql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20DAX-F2C811?logo=powerbi&logoColor=black)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-F37626?logo=jupyter&logoColor=white)
![Data](https://img.shields.io/badge/Data-UCI%20Online%20Retail%20II-555)

![Executive Commercial Overview](reports/screenshots/1_executive_overview.jpg)

> **Data note.** This project uses the public *UCI Online Retail II* dataset: a UK-based online giftware retailer whose customers are mostly wholesalers. All figures are **revenue** in GBP. The source has no cost data, so nothing here measures profit or margin.

---

## Table of contents
1. [Project summary](#1-project-summary)
2. [Business problem](#2-business-problem)
3. [Tools and skills](#3-tools-and-skills)
4. [Dashboard](#4-dashboard)
5. [Insights and recommendations](#5-insights-and-recommendations)
6. [Approach](#6-approach)
7. [Data cleaning highlights](#7-data-cleaning-highlights)
8. [Data model](#8-data-model)
9. [Validation](#9-validation)
10. [Repository structure](#10-repository-structure)
11. [How to run](#11-how-to-run)
12. [Limitations](#12-limitations)
13. [Data source and licence](#data-source-and-licence)

---

## 1. Project summary

| | |
|---|---|
| **Scope** | Two fiscal years (FY2010 vs FY2011, fiscal year = Dec to Nov), ~40 countries, 4,700+ SKUs, 5,800+ identified customers |
| **Raw data** | 1,067,371 transaction lines, £19.29m invoiced |
| **Output** | Clean star schema, 15 SQL analyses, 39 DAX measures, 5-page Power BI report, 8 documented insights, executive deck, project report |
| **Result** | One reconciled view of commercial performance, with every KPI checked in Python, SQL and DAX |

## 2. Business problem

Senior management at an online wholesaler receives revenue figures from several teams that never match. Cancellations, duplicates, marketplace fees and missing customer IDs are treated differently by each team. Nobody can say with confidence whether the business is growing, what is driving it, or where it is exposed.

**Goal:** one trusted, reconciled view of commercial performance that answers:
1. Are we growing, and what is driving it?
2. Which products carry the business?
3. Which markets are strong, weak or fragile?
4. How do customers buy, and are we keeping them?
5. Where are we exposed to concentration risk?
6. Where should we act next?

## 3. Tools and skills

| Area | What was used |
|---|---|
| **Data cleaning and EDA** | Python, pandas, Jupyter: profiling, 9 ordered cleaning rules with a reconciliation log |
| **SQL** | MySQL 8: CTEs, window functions, cohort and price-volume-mix analysis (15 queries) |
| **Data modelling** | Star schema (Sales fact + Calendar, Product, Customer, Country), Dec-Nov fiscal calendar |
| **DAX** | 39 measures: time intelligence (LY, YoY), growth drivers, concentration, segmentation, dynamic text |
| **Power BI** | PBIP project format (TMDL + PBIR) so the report lives in Git; custom theme |
| **Visualisation** | matplotlib charts for the written insights; a self-contained HTML/SVG web dashboard (no server, no licence) |
| **Communication** | Insight write-up, 11-slide management deck, full project report |

## 4. Dashboard

### Executive Commercial Overview
Net revenue vs last year, growth-driver tree (customers × orders per customer × order value), regions, product groups and a key takeaway written by DAX from the current filters.
![Executive Commercial Overview](reports/screenshots/1_executive_overview.jpg)

### Product Performance
SKU ranking, contribution, growth, return rate and ABC concentration.
![Product Performance](reports/screenshots/2_product_performance.jpg)

### Market Performance
Market scorecard, UK dependence, and number of accounts vs revenue per account by country.
![Market Performance](reports/screenshots/3_market_performance.jpg)

### Customer Insights
New vs returning customers, repeat rate, top-10 account share, customer segments and an account scorecard.
![Customer Insights](reports/screenshots/4_customer_insights.jpg)

### Insights & Recommended Actions
What the data says for FY2011 vs FY2010, and what a commercial team should do next.
![Insights & Actions](reports/screenshots/5_insights_actions.jpg)

### Live web dashboard
The same story as a single web page anyone can open from a link: 5 tabs (Overview, Products, Markets, Customers, Insights & Actions), hover tooltips, a region filter and sortable tables, including the win-back list of 620 accounts. Every number is computed from `data/processed` by [`src/build_web_dashboard.py`](src/build_web_dashboard.py).
[Open the live dashboard](https://analystuttam.github.io/commercial-performance-intelligence/)

![Web dashboard overview](reports/screenshots/web_overview.png)

## 5. Insights and recommendations

### Headline KPIs

**FY2011 (Dec 2010 to Nov 2011) vs FY2010**

| KPI | FY2011 | vs FY2010 |
|---|---:|---:|
| Net revenue (product sales − returns) | £9.29m | **+1.5%** |
| Units sold | 5.17m | **−8.0%** |
| Orders | 18,955 | −4.0% |
| Average order value | £502.06 | +5.5% |
| Average selling price | £1.84 | +10.1% |
| Active identified customers | 4,292 | +1.3% |
| Revenue from identified customers | £7.89m | **−2.5%** |
| Unidentified revenue share | 15.1% | +3.5 pts |
| Return rate | 2.4% | −0.2 pts |

### Key insights

1. **Growth came from range and mix, not volume.** New SKUs added £1.97m. Continuing SKUs lost £1.00m on volume and £0.15m on price. The 10% rise in selling price is a mix effect, not price increases.
2. **All net growth sits in revenue with no Customer ID.** Identified-customer revenue fell 2.5%, while unidentified revenue rose 32%. Customer KPIs should not be trusted until ID capture is fixed.
3. **The year is decided in September to November.** Sep-Nov produced 38% of FY2011 revenue. November (£1.43m) was about three times April (£0.48m).
4. **Heavy UK dependence, fragile international markets.** The UK is 84% of revenue and was flat (−0.6%). France (+58%, active accounts 43 → 86) and Germany (+11%) grew broadly, but Netherlands (98% one account), Australia (90% one account) and Ireland (93% two accounts) are really key accounts, not markets.
5. **A small group of accounts carries the business.** The top 1% of identified accounts (43) produced 30% of identified revenue. Customers with 10+ orders are 8.5% of accounts but 52% of identified revenue.
6. **First-time buyers rarely become regulars.** 63.9% of FY2010 customers bought again, but 36% of FY2011 customers ordered only once and produced just 7% of revenue.
7. **620 accounts went quiet in the peak season.** They spent £262k in Jun-Aug 2011, then placed no order in Sep-Nov.
8. **Returns are low (2.4%)**, with spikes in May 2010 (5.8%) and April 2011 (6.5%) worth explaining.

<p align="center">
  <img src="reports/figures/02_growth_drivers.png" width="49%" alt="Growth drivers">
  <img src="reports/figures/03_pvm_bridge.png" width="49%" alt="Gross sales bridge">
</p>

Full write-up with evidence, implications and limitations: [`reports/commercial_insights.md`](reports/commercial_insights.md)

### Recommendations

| # | Action | Evidence |
|---|---|---|
| 1 | Win back the 620 accounts that missed the peak, ranked by lifetime revenue | £262k spent in the prior 3 months |
| 2 | Key-account programme for the top 50 accounts, with an early-warning trigger | Top 1% = 30% of identified revenue |
| 3 | Fix Customer ID capture before relying on customer KPIs | 15.1% of revenue unattributed |
| 4 | Invest in France and Germany, where growth is broad-based | +£84k combined, +71 accounts |
| 5 | "Second order" programme for one-time buyers | 1,550 one-order customers in FY2011 |
| 6 | Track new-product revenue as a managed KPI | New SKUs = 21% of FY2011 gross sales |

Presentation: [`reports/executive_insights.pdf`](reports/executive_insights.pdf) · Project report: [`reports/project_document.pdf`](reports/project_document.pdf)

## 6. Approach

| Phase | What | Where |
|---|---|---|
| 1. Business understanding | Stakeholders, 24 business questions, KPI dictionary | [`docs/01_business_understanding.md`](docs/01_business_understanding.md) |
| 2. Data understanding | Profiling: sheets, types, missing values, duplicates, cancellations, codes, outliers | [`notebooks/`](notebooks/01_data_cleaning_and_exploration.ipynb) |
| 3. Cleaning | 9 ordered, logged rules; star-schema export; automated checks | [`src/cleaning.py`](src/cleaning.py), [`reports/data_quality_report.md`](reports/data_quality_report.md) |
| 4. SQL analytics | 15 queries with CTEs and window functions | [`sql/commercial_analysis.sql`](sql/commercial_analysis.sql), [`reports/sql_results.txt`](reports/sql_results.txt) |
| 5-6. Model and DAX | Star schema, Dec-Nov fiscal calendar, 39 measures | [`docs/04_data_model_and_dax.md`](docs/04_data_model_and_dax.md) |
| 7. Dashboard | 5 Power BI pages | [`powerbi/`](powerbi/), [`docs/05_dashboard_specification.md`](docs/05_dashboard_specification.md) |
| 8. Insights | 8 findings with evidence, implication, action and limitations | [`reports/commercial_insights.md`](reports/commercial_insights.md) |
| 9. Presentation | 11-slide management deck | [`reports/executive_insights.pdf`](reports/executive_insights.pdf) |

## 7. Data cleaning highlights

| Issue | Scale | Treatment |
|---|---|---|
| The two Excel sheets overlap (1-9 Dec 2010 in both) | 22,523 rows, £377k | Proved identical in code, one copy removed |
| Exact duplicate lines | 11,812 rows | Removed (documented assumption) |
| Marketplace fees, bad debt, bank charges, samples, tests, vouchers | 396 rows, −£417k | Excluded: not sales |
| Stock write-offs (negative qty on normal invoices) | 3,392 rows | Excluded: inventory, not returns |
| Large orders reversed within 24h | 3 pairs | Both legs removed |
| Missing Customer ID | 13.6% of net revenue | Kept as "Unknown"; never counted as a customer |
| Cancellations | 17,912 product lines | Kept as negative return lines |

**Reconciliation:** raw (1,067,371 rows, £19,287,250.57) reconciles exactly to clean (1,026,646 rows, £19,271,847.97) plus logged removals.

## 8. Data model

```mermaid
erDiagram
    Calendar ||--o{ Sales : "Date = invoice_date"
    Product  ||--o{ Sales : "stock_code"
    Customer ||--o{ Sales : "customer_id"
    Country  ||--o{ Sales : "country"
```

<details>
<summary><b>Data dictionary</b></summary>

**Sales** (fact, one row per invoice line)

| Column | Description |
|---|---|
| sales_line_id | Surrogate key |
| invoice_no | Invoice number; `C` prefix = cancellation |
| invoice_date | Invoice date (time removed in Power BI) |
| stock_code | Product code → Product |
| customer_id | Customer → Customer; `Unknown` when missing |
| is_identified_customer | TRUE when the raw Customer ID was present |
| country | Invoice country → Country |
| txn_type | `Sale` or `Return` |
| line_category | `Product`, `Postage & Carriage`, `Discount`, `Manual Adjustment` |
| quantity | Units; negative on returns |
| unit_price | Price per unit, GBP |
| line_value | quantity × unit_price, GBP; negative on returns |

**Product:** stock_code, product_description (canonical), product_group (keyword-based, approximate), abc_class, first/last sold date.
**Customer:** customer_id, primary_country, first/last purchase date, cohort_month, lifetime orders and net revenue, recency_days, customer_segment.
**Country:** country (raw key), country_name, region, is_domestic.
**Calendar:** date, month, year-month, fiscal year (Dec-Nov), fiscal month, flags for full fiscal year and data availability.

</details>

## 9. Validation

Headline KPIs are calculated three ways: Python ([`src/kpi_reference.py`](src/kpi_reference.py)), SQL and DAX. Python and SQL agree exactly ([`reports/kpi_reference.csv`](reports/kpi_reference.csv)). Expected DAX values are listed in [`docs/04_data_model_and_dax.md`](docs/04_data_model_and_dax.md#7-validation-expected-values). The Power BI model (TMDL) was parsed with Microsoft's Analysis Services library, and the report files were validated against Microsoft's published PBIR JSON schemas.

## 10. Repository structure

```
commercial-performance-intelligence/
├── data/                README with download steps (raw and processed data are git-ignored)
├── docs/                web dashboard (index.html), business understanding, data model & DAX, dashboard spec, project document source
├── notebooks/           01_data_cleaning_and_exploration.ipynb
├── powerbi/             commercial_dashboard.pbip (+ .SemanticModel, .Report), theme, generator script
├── presentation/        deck generator
├── reports/
│   ├── screenshots/     Power BI page screenshots and web dashboard screenshots (web_*.png)
│   ├── figures/         analysis charts
│   ├── commercial_insights.md, data_quality_report.md, sql_results.txt, kpi_reference.csv
│   └── executive_insights.pdf/.pptx, project_document.pdf/.docx
├── sql/                 00_schema_and_load.sql, commercial_analysis.sql
├── src/                 cleaning.py, kpi_reference.py, make_figures.py, build_web_dashboard.py
├── requirements.txt
└── README.md
```

## 11. How to run

```bash
git clone https://github.com/analystuttam/commercial-performance-intelligence.git
cd commercial-performance-intelligence
pip install -r requirements.txt

# 1. Data: download from UCI and place the Excel file at data/raw/online_retail_II.xlsx
#    https://archive.ics.uci.edu/dataset/502/online+retail+ii

# 2. Clean (writes data/processed/*.csv and the cleaning log)
python src/cleaning.py

# 3. Validation values and charts
python src/kpi_reference.py
python src/make_figures.py

# Web dashboard (writes docs/index.html; open it in any browser)
python src/build_web_dashboard.py

# 4. SQL (MySQL 8, LOCAL INFILE enabled)
mysql --local-infile=1 -u <user> -p < sql/00_schema_and_load.sql
mysql -u <user> -p commercial_bi < sql/commercial_analysis.sql

# 5. Power BI: open powerbi/commercial_dashboard.pbip in Power BI Desktop,
#    set the DataFolder parameter to <repo>\data\processed\ and refresh.
#    (Optional) regenerate the project from code: python powerbi/build_pbip.py
```

## 12. Limitations

- Revenue only: no cost data, so no margin or profitability.
- 13.6% of net revenue has no customer, so customer KPIs describe about 86% of the business.
- Returns are booked when they happen, not against the original order.
- Product groups are keyword-based and approximate.
- No market totals (no market share), no targets (no vs-plan), no CRM or promotion data.

## Data source and licence

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The raw data is not redistributed in this repository.

---

**Author:** Uttam Kumar, Data Analyst (SQL · Python · Power BI)
