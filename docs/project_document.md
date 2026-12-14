---
title: "Commercial Performance Intelligence Dashboard"
subtitle: "Project report: business case, approach, findings and interview preparation"
author: "Uttam"
date: "December 2026"
---

# Document control

| Item | Detail |
|---|---|
| Purpose | Portfolio project prepared for the Commercial BI & Insights Specialist role (Nespresso, Machine Partners, Bengaluru) |
| Data | UCI Online Retail II (Chen, 2012), CC BY 4.0. A UK online giftware wholesaler. **Not Nestlé or Nespresso data** |
| Tools | Python (pandas), MySQL 8, Power BI (PBIP, TMDL, DAX), Git |
| Status | Analysis complete. Dashboard generated as a Power BI Project and ready to open in Power BI Desktop |
| Measures | Revenue only. The source contains no costs, so no profit or margin figures appear in this document |

# 1. Executive summary

**The situation.** A multinational online retailer sells to about 4,300 identified business and consumer accounts in 40 countries. Leadership received revenue figures from several teams that never matched, because cancellations, duplicates, fees and missing customer IDs were treated differently. Nobody could say with confidence whether the business was growing, or why.

**What was built.** A reconciled single source of truth (1.07 million raw transaction lines cleaned to 1.03 million, reconciled to the penny), a documented KPI dictionary, 15 analytical SQL queries, a star-schema Power BI model with 39 DAX measures, a four-page dashboard, and an executive presentation.

**What it found.**

1. **Net revenue grew 1.5% to £9.29m, but volume fell 8%.** Growth came from new, higher-priced products (+£1.97m), while the continuing range lost £1.15m.
2. **All net growth sits in revenue without a Customer ID.** Identified-customer revenue fell 2.5%. Unattributed revenue rose 32% to 15.1% of the total.
3. **The business is concentrated:** 84% UK, 38% of the year in September to November, and 43 accounts (top 1%) delivering 30% of identified revenue.
4. **International growth is fragile:** Netherlands, Ireland and Australia are each one or two accounts. France and Germany show broad-based growth.
5. **620 accounts went quiet in the peak season**, after spending £262k in the three months before.

**What it recommends.** A win-back campaign for the 620 accounts, a key-account programme for the top 50, mandatory Customer ID capture on trade orders, market development in France and Germany, a second-order programme for first-time buyers, and new-product revenue as a managed KPI.

# 2. Why this project, for this role

The role sits in Nespresso's Digital and Tech team, supporting the global **Machine Partners** business: coffee machines sold through retail partners and OEM manufacturers. Its core work, from the job description, is:

- monitoring performance against the operating plan (OP) and last year, and explaining drivers, trends and anomalies;
- consolidating and **reconciling** data from partners, OEMs, CRM, ERP and market data into one view;
- building dashboards and automated reporting packs for partner business reviews;
- **KPI stewardship**: defining standard KPIs, documenting their logic and running data checks;
- turning analysis into executive-ready recommendations.

This project rehearses exactly that work on real, messy transaction data. The dataset's customers are mostly wholesalers, so they behave like a partner base.

| What the role needs | Where this project shows it |
|---|---|
| Performance vs last year, with drivers | YoY on a like-for-like fiscal year; customers × frequency × order value driver tree; price-volume-mix bridge |
| Reconciling multiple sources | Two overlapping extracts, fees and adjustments mixed with sales; a raw-to-clean reconciliation that balances exactly |
| KPI stewardship | KPI dictionary, data-quality report, implicit measures disabled in the model, a Finance reconciliation table on the dashboard |
| Dashboards and reporting packs | Four-page Power BI report, stored as a PBIP project in Git |
| Partner business reviews | Account scorecard, key-account concentration, at-risk account list |
| Executive narratives | 11-slide management presentation with recommendations and limitations |
| SQL and data modelling | 15 MySQL 8 queries with CTEs and window functions; star schema with a fiscal calendar |

**How the concepts translate to Machine Partners**

| In this project | At Nespresso Machine Partners |
|---|---|
| Customer account | Retail partner or OEM |
| Net revenue (product sales minus returns) | Sell-in, net of returns |
| Country / region | Market / zone |
| Largest-account share per market | Partner concentration per market |
| Price-volume-mix bridge vs last year | Variance bridge vs OP and LY (price, volume, mix, distribution) |
| At-risk accounts list | Partners below run-rate, input to partner business reviews |
| Seasonality (Sep-Nov peak) | Q4 and promotion peaks, machine forecast vs demand |
| Unidentified Revenue % | Data-coverage KPIs: share of partner data received, matched to master data |

# 3. Business problem and objectives

**Problem statement.** Senior management lacks a consolidated, trusted view of commercial performance. Without one, it cannot tell whether growth is real, what drives it, or where the business is exposed.

**Objectives**

1. One reconciled revenue number with documented definitions.
2. Explain performance versus last year through its drivers.
3. Show product, market and customer performance in one place.
4. Identify concentration risks and concrete commercial opportunities.
5. Make every number reproducible from code.

# 4. Stakeholders and requirements

| Stakeholder | Decision | Requirement | Where it is answered |
|---|---|---|---|
| Commercial Director | Where to invest; which risks to manage | Net revenue vs LY, growth drivers, top risks | Executive Overview page |
| Finance / FP&A | Monthly reporting, reconciliation | Net revenue with returns separate; bridge to total invoiced | Reconciliation table; data-quality report |
| Category / product managers | Keep, grow or review products | SKU ranking, contribution, Pareto, return rate | Product Performance page |
| Market managers | Market plans | Revenue, growth and account base by country | Market Performance page |
| Key account / sales managers | Account reviews, win-back | Account scorecard, segments, at-risk list | Customer Insights page; SQL Q10 |
| Supply planning | Stock timing | Seasonality, units by product | Executive and Product pages |
| Data / IT owner | Data quality | Documented rules and automated checks | Data-quality report; pipeline assertions |

# 5. Scope, data and limitations

**Data source.** Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licence CC BY 4.0 (sharing allowed with attribution). The raw file is not stored in the repository. The README explains how to download it.

**Coverage.** 1 December 2009 to 9 December 2011; 1,067,371 raw lines; 43 country values; about 4,700 product codes.

**In scope.** Revenue, units, orders, customers, products, markets, returns, retention, concentration.

**Out of scope (data not available).** Profit and margin (no costs), market share (no market totals), performance vs plan (no targets), promotion effects (no promotion flags), reasons for customer behaviour (no CRM data).

# 6. Approach

| Phase | Work | Output |
|---|---|---|
| 1. Business understanding | Scenario, stakeholders, 24 business questions, KPI dictionary | `docs/01_business_understanding.md` |
| 2. Data understanding | Profiling: structure, missing values, duplicates, cancellations, codes, outliers | Notebook, Part A |
| 3. Cleaning | 9 ordered, logged rules; star-schema export; automated checks | `src/cleaning.py`, data-quality report |
| 4. SQL analytics | 15 queries: trends, YoY, markets, products, Pareto, behaviour, retention, cohorts, PVM bridge, at-risk accounts | `sql/commercial_analysis.sql`, results |
| 5-6. Model and DAX | Star schema, fiscal calendar, 39 documented measures | Power BI semantic model (TMDL) |
| 7. Dashboard | Four pages, each answering named questions | Power BI report (PBIR) |
| 8. Insights | 8 findings: observation, evidence, implication, action, limitation | `reports/commercial_insights.md` |
| 9. Presentation | 11-slide management deck | `reports/executive_insights.pdf` |
| 10. Portfolio | Repository, README, documentation | GitHub |

**Quality controls.** Raw data never modified; every exclusion saved with its reason; rows and value reconciled in code; key integrity asserted; headline KPIs calculated independently in Python and SQL (they agree exactly), with documented expected values for DAX.

# 7. Data quality and cleaning

| Issue | Scale | Treatment |
|---|---|---|
| Overlapping extracts (1-9 Dec 2010 in both sheets) | 22,523 rows, £377k | Proved identical, removed one copy |
| Exact duplicate lines | 11,812 rows, £54k | Removed (documented assumption) |
| Fees, bad debt, bank charges, samples, tests, vouchers | 396 rows, about -£417k | Excluded: not sales |
| Stock write-offs (negative quantity on normal invoices) | 3,392 rows, 569k units | Excluded: inventory, not returns |
| Zero prices | 2,595 rows | Excluded |
| Large orders reversed within 24h | 3 pairs, £285k gross | Both legs removed |
| Missing Customer ID | 13.6% of net revenue | Kept as "Unknown"; never counted as a customer |
| Cancellations | 17,912 product lines | Kept as returns, booked when they happen |
| Postage, discounts, manual adjustments | £383k net | Kept, reported separately from product revenue |

Full detail: `reports/data_quality_report.md`.

# 8. Data model and KPI definitions

**Model.** A star schema: one Sales fact (invoice-line grain) and four dimensions (Product, Customer, Country, Calendar). All relationships are many-to-one with single-direction filtering. The calendar uses a December-November fiscal year so that FY2010 and FY2011 are complete, comparable years.

**Core definitions**

| KPI | Definition |
|---|---|
| Gross Sales | Value of product sale lines |
| Returns Value | Value of product cancellations, as a positive number |
| **Net Revenue** | Gross Sales − Returns Value. The headline. Revenue, not profit |
| Orders | Distinct sales invoices with a product line |
| Average Order Value | Gross Sales ÷ Orders |
| Active Customers | Distinct identified customers with a product sale |
| Revenue per Customer | Identified net revenue ÷ Active Customers |
| Unidentified Revenue % | Net revenue with no Customer ID ÷ Net Revenue |
| Net Revenue YoY % | vs the same dates last year, like-for-like |
| Product / Country Contribution % | Share of net revenue within the current selection |
| Top 20% SKU Revenue Share % | Pareto check on product concentration |
| Repeat Customer Rate % | Customers with 2+ orders ÷ Active Customers |

All 39 measures, with their DAX: `docs/04_data_model_and_dax.md`.

# 9. The dashboard: problems it solves

| Page | The problem today | What the page does |
|---|---|---|
| **Executive Commercial Overview** | Leadership gets conflicting numbers and can't see why revenue moved | One reconciled net revenue figure, YoY, a driver tree (customers, frequency, order value), regions, categories and a Finance reconciliation, on one screen |
| **Product Performance** | Category managers can't see which products carry the business or how concentrated the range is | SKU ranking with growth, contribution and return rate; change by product group; revenue by ABC class |
| **Market Performance** | Market growth figures hide that some markets are one account | Market scorecard with accounts and revenue per account; change by country; accounts-vs-value scatter that exposes concentration |
| **Customer Insights** | Sales has no early warning on slipping accounts | New vs returning customers, repeat rate, top-10 share, segments, and an account scorecard for business reviews |

**How this helps a commercial team like Nespresso's**

- **Faster, trusted monthly reviews.** One definition of each KPI, so meetings discuss the business, not the numbers.
- **Drivers, not just totals.** The driver tree and the price-volume-mix bridge explain why revenue moved, which is what an OP or business review needs.
- **Concentration made visible.** Showing accounts and largest-account share next to market growth prevents wrong conclusions such as "Australia +366%".
- **Action lists, not only charts.** The at-risk account list and account scorecard go straight into partner reviews.
- **Self-service.** Slicers for year, region, product group and ABC class let managers answer their own follow-up questions.

# 10. Key findings and recommendations

| # | Finding | Recommendation |
|---|---|---|
| 1 | Growth came from new products and mix; units -8%, continuing range -£1.15m | Manage new-product revenue as a KPI; review A-items losing volume |
| 2 | Identified revenue -2.5%; unattributed revenue +32% (15.1% share) | Fix Customer ID capture before relying on customer KPIs |
| 3 | Sep-Nov = 38% of revenue | Seasonal targets; commit A-item stock before September |
| 4 | UK 84%, flat; NL, IE, AU are one or two accounts; France and Germany broad-based | Manage NL/IE/AU as key accounts; develop France and Germany |
| 5 | Top 1% of accounts = 30% of identified revenue; several large accounts declining | Key-account programme for the top 50 |
| 6 | 36% of customers order once and give 7% of revenue | Second-order programme |
| 7 | 620 accounts silent during the peak after £262k in Jun-Aug | Ranked win-back list for Sales |
| 8 | Return rate low (2.4%) with SKU and month spikes | Quality check on two top SKUs and the April 2011 spike |

Full evidence, implications and limitations for each finding: `reports/commercial_insights.md`.

# 11. Risks and limitations

- **Revenue is not profit.** No costs, so no margin. Product and customer rankings could change once margin is known.
- **Customer coverage.** 13.6% of net revenue has no customer, so customer KPIs describe 86% of the business.
- **Attribution of returns.** Returns are booked when they happen, not against the original sale.
- **Product groups are approximate.** Built from keywords in free-text descriptions.
- **Two years of history.** A thin base for seasonality and trend conclusions.
- **Context missing.** No CRM, pricing or promotion data, so the analysis shows what changed but not why.

# 12. Roadmap

| Horizon | Step |
|---|---|
| Next | Add cost of goods (gross margin); add OP targets (vs plan); resolve the Customer ID gap |
| Then | Automated refresh (database + Power BI service); data tests with alerts; row-level security by market |
| Later | Forecasting (actuals plus plan for remaining months); drill-through account pages for business reviews; external market data for share |

# 13. How to present this project in an interview

**60-second version.**
"I built a commercial performance dashboard on 1 million real retail transactions. First I made the numbers trustworthy: I found that the two source extracts overlapped and double-counted £377k, separated fees and write-offs from sales, and reconciled raw to clean to the penny. Then I defined every KPI, built a star schema and 39 DAX measures, and validated them against SQL and Python. The analysis showed revenue grew 1.5% while units fell 8%: growth came from new higher-priced products, and all of it sat in revenue without a customer ID. I turned that into six actions, such as a win-back list of 620 accounts that went quiet in peak season."

**STAR structure**

- **Situation:** leadership had conflicting revenue figures and no view of drivers or risks.
- **Task:** one trusted view of performance, with drivers, risks and actions.
- **Action:** cleaning pipeline with logged rules; KPI dictionary; SQL analysis; star schema and DAX; four-page dashboard; three-way validation.
- **Result:** a reconciled baseline, eight evidence-based findings with stated limitations, and six prioritised actions with owners and KPIs.

**Three things to say without being asked**

1. "Revenue is not profit. The data has no costs, so I didn't calculate margin."
2. "I validated every headline number in Python, SQL and DAX."
3. "I'm least sure about the unidentified-revenue finding, and here is why."

# 14. Repository map

| Path | Contents |
|---|---|
| `README.md` | Project overview and setup |
| `data/README.md` | Data source, licence, download steps |
| `notebooks/01_data_cleaning_and_exploration.ipynb` | Part A profiling, Part B cleaning evidence |
| `src/cleaning.py` | Reproducible cleaning pipeline |
| `src/kpi_reference.py` | Independent KPI calculation for validation |
| `src/make_figures.py` | Evidence charts |
| `sql/00_schema_and_load.sql` | MySQL schema, load and calendar |
| `sql/commercial_analysis.sql` | 15 commercial queries |
| `powerbi/commercial_dashboard.pbip` | Power BI project (model + report) |
| `docs/` | Business understanding, data model and DAX, dashboard spec, interview questions, this document |
| `reports/` | Data-quality report, insights, SQL results, KPI reference, figures, executive presentation |

# Appendix. Interview question bank

The full bank (20 technical, 15 commercial analytics, 10 scenario and 10 hiring-manager questions, with model answers drawn from this project) follows.

