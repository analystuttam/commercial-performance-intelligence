# Phase 1: Business Understanding

**Project:** Commercial Performance Intelligence Dashboard
**Author:** Uttam · **Status:** Draft for review · **Phase:** 1 of 10

---

## 0. Why this phase comes first

Most portfolio dashboards start with charts. A Commercial BI hiring manager starts with a different question: *"What decision does this help someone make?"* This phase fixes the decisions, the people, and the exact definitions of every number **before** we touch the data. If two people calculate "revenue" differently, the dashboard is wrong no matter how good it looks.

---

## 1. What the Nestlé role actually needs (and how this project maps to it)

The posting is for **Nespresso (Digital & Tech), supporting the global Machine Partners business**, reporting to the Global Head of Machine Partnership. Nespresso sells coffee machines through partners (retailers and OEM manufacturers), so the work is mostly **B2B commercial performance**: sell-in and sell-out, distribution, market share, forecast vs demand, profitability, and partner business reviews.

| What the job asks for | How this project proves it | Honest gap |
|---|---|---|
| Monitor performance vs **last year**, find drivers, trends and anomalies | YoY on a like-for-like basis, Price-Volume-Mix bridge, monthly anomaly flags | No OP/budget in the data, so no "vs plan" |
| Consolidate and **reconcile** data from many sources | Two Excel sheets with an overlap, cancellations, adjustments; a reconciliation from raw to reported totals | Single source, not CRM + ERP + Nielsen |
| **KPI stewardship**: define standard KPIs, document logic, run data checks | This KPI dictionary plus a data-quality report in Phase 3 | |
| Dashboards and automated reporting packs | Power BI (PBIP, version-controlled in Git) | |
| Partner business reviews | An **account (customer) scorecard** view: the dataset's customers are largely wholesalers, which behaves like a partner/account base | They are not Nespresso partners; we say so |
| Executive-ready narratives | Phase 8 insights + Phase 9 management deck | |
| Excel, SQL, data modelling, Power BI | Python cleaning, SQL with CTEs/windows, star schema, DAX | **Microsoft Access** is listed as a requirement. Worth a small add-on later |
| 3+ years in Commercial BI | — | You have ~2 years. The project has to close that gap by showing judgment, not just tools |

**The positioning line for your interview:** *"I treated an online wholesaler's transaction data the way a Machine Partners analyst would treat partner sell-in data: one reconciled source of truth, standard KPI definitions, performance vs last year with the drivers explained, and an account scorecard for business reviews."*

---

## 2. Business scenario

**Company (fictional framing, real data):** a UK-based online wholesaler of giftware selling to business accounts and consumers in ~40 countries. Source: UCI Online Retail II, Chen (2012), CC BY 4.0. The UCI page states that many of its customers are wholesalers. **It is not Nestlé data and we never present it as such.**

**You are:** Commercial BI Analyst reporting to the Commercial Director.

**The problem:** Leadership gets revenue from three places (finance export, sales spreadsheets, the web platform) and the numbers never match. Cancellations and returns are netted differently by each team. Nobody can say with confidence whether growth came from more customers, bigger orders, or higher prices, or how dependent the business is on a few products, accounts and the home market.

**The mandate:** build one trusted, reconciled view of commercial performance that answers:

1. Are we growing, and what is driving it?
2. Which products carry the business, and which are dead weight?
3. Which markets are strong, weak, or under-developed?
4. How do our accounts buy, and are we keeping them?
5. Where are we exposed (concentration risk)?
6. Where should we act next?

---

## 3. Stakeholders and what each one needs

| Stakeholder | Decision they make | What they need from us | Cadence | Dashboard page |
|---|---|---|---|---|
| **Commercial Director** (primary sponsor) | Where to invest, which markets/accounts to prioritise | Net revenue vs LY, growth drivers, top risks, 3 actions | Monthly | Executive Overview |
| **Finance / FP&A** | Reporting, forecasts, reconciliation to the ledger | Net revenue with returns shown separately, a clear bridge from raw data to reported number | Monthly close | Executive Overview + DQ notes |
| **Category / Product Manager** | Assortment: keep, grow, delist SKUs | SKU ranking, contribution %, Pareto curve, return rate by SKU, price trend | Monthly | Product Performance |
| **Country / Market Managers** | Market plans and targets | Revenue and growth by country, share of total, accounts per market | Monthly / quarterly | Market Performance |
| **Key Account / Sales Managers** | Account reviews (the "partner business review") | Account scorecard: revenue, frequency, AOV, recency, trend, return rate | Per review | Customer Insights |
| **Supply Chain / Planning** | Stock and demand planning | Units by month and SKU, seasonality peaks | Monthly | Product Performance |
| **Data / IT owner** | Data quality and access | Documented rules, DQ checks, refresh process | Each refresh | README + DQ report |

**Interview point:** naming stakeholders is easy. What matters is linking each one to a **decision**. If a visual helps no decision, it does not go on the dashboard.

---

## 4. Business-question framework

Each question is tagged by type: **D** = descriptive (what happened), **Dg** = diagnostic (why), **R** = risk, **A** = action. Priority: P1 must be on the dashboard, P2 nice to have.

### 4.1 Revenue and growth
| # | Question | Type | Priority |
|---|---|---|---|
| G1 | What is net revenue by month, and how does it compare with the same month last year? | D | P1 |
| G2 | Is growth coming from more customers, more orders per customer, or bigger orders? (Revenue = Customers × Orders/Customer × AOV) | Dg | P1 |
| G3 | How much of the change is price, volume or product mix? (PVM bridge) | Dg | P2 |
| G4 | How seasonal is the business, and how much of the year rests on Q4? | D/R | P1 |
| G5 | How much revenue is lost to cancellations and returns, and is it getting worse? | D/R | P1 |

### 4.2 Product
| # | Question | Type | Priority |
|---|---|---|---|
| P1 | Which SKUs generate the most net revenue and units? | D | P1 |
| P2 | What share of revenue comes from the top 20% of SKUs (Pareto)? | R | P1 |
| P3 | Which SKUs are growing or declining fastest vs LY? | Dg | P1 |
| P4 | Which SKUs have unusually high return rates? | R | P2 |
| P5 | How many SKUs are "long tail" (sold rarely, low revenue), and are they candidates for review? | A | P2 |

### 4.3 Market
| # | Question | Type | Priority |
|---|---|---|---|
| M1 | What is each country's revenue, share of total and YoY growth? | D | P1 |
| M2 | How dependent are we on the home market (UK vs rest of world)? | R | P1 |
| M3 | Which international markets have high revenue per account but few accounts (room to expand)? | A | P1 |
| M4 | Which markets are declining? | Dg | P2 |

### 4.4 Customer / account
| # | Question | Type | Priority |
|---|---|---|---|
| C1 | How many active, identified accounts do we have each month, and how many are new vs returning? | D | P1 |
| C2 | What share of accounts buy again (repeat rate), and how often? | D | P1 |
| C3 | Do cohorts of new accounts keep buying in later months (retention)? | Dg | P2 |
| C4 | What share of revenue comes from the top 10 / top 1% of accounts? | R | P1 |
| C5 | Which previously active accounts have gone quiet (at-risk / lapsed)? | A | P1 |
| C6 | How much revenue cannot be tied to a customer (missing ID), and does that limit our conclusions? | R | P1 |

---

## 5. KPI dictionary (v1, to be validated in Phase 2)

**Base definitions used everywhere**

- **Line value** = `Quantity × Price`.
- **Product line** = a row whose `StockCode` is a real product. Non-product codes (postage, fees, adjustments, discounts, samples, etc.) are excluded from product KPIs and reported separately. The exact list is a Phase 2 task.
- **Sales line** = product line, invoice does **not** start with `C`, quantity > 0, price > 0.
- **Cancellation/return line** = invoice starts with `C` (or quantity < 0). Kept, not deleted, so returns stay visible.
- **Identified customer** = `Customer ID` is not null. Blank IDs count in revenue but **never** in customer counts.
- **Revenue ≠ profit.** The data has no cost of goods, so every KPI below is revenue-based. There is no margin KPI.

| # | KPI | Business definition | Calculation logic | Grain / notes |
|---|---|---|---|---|
| 1 | **Gross Sales** | Value of everything ordered | Σ line value of sales lines | Before returns |
| 2 | **Returns & Cancellations Value** | Value given back | \|Σ line value of cancellation lines\| | Shown as a positive number |
| 3 | **Net Revenue** (headline) | What we actually kept | Gross Sales − Returns & Cancellations | The one revenue number. Excludes non-product codes |
| 4 | **Return Rate %** | How much of what we sell comes back | Returns Value ÷ Gross Sales | By SKU, country, account |
| 5 | **Units Sold (net)** | Volume | Σ quantity (sales lines) − Σ \|quantity\| (cancellation lines) | Planning view |
| 6 | **Orders** | Number of completed invoices | Distinct invoices among sales lines | Cancelled invoices excluded |
| 7 | **Average Order Value (AOV)** | Typical order size | Gross Sales ÷ Orders | Use Gross, because a return isn't tied to the same order in the same period |
| 8 | **Average Selling Price (ASP)** | Price per unit | Gross Sales ÷ Gross Units | Used in the PVM bridge |
| 9 | **Active Customers** | Accounts buying in the period | Distinct identified Customer IDs with ≥1 sales line | Blank IDs excluded |
| 10 | **Revenue per Customer** | Account value | Net Revenue from identified customers ÷ Active Customers | Numerator must also exclude blank-ID revenue |
| 11 | **Orders per Customer** | Purchase frequency | Orders by identified customers ÷ Active Customers | |
| 12 | **Unidentified Revenue %** | Data coverage risk | Net Revenue with blank ID ÷ Net Revenue | A trust KPI. If high, customer insights cover only part of the business |
| 13 | **Net Revenue YoY %** | Growth vs last year | (Current − Same period LY) ÷ Same period LY | **Like-for-like only:** data ends 9 Dec 2011, so December must be compared with 1–9 Dec of the prior year, or excluded |
| 14 | **Net Revenue MoM %** | Short-term momentum | (This month − Prior month) ÷ Prior month | Noisy with seasonality; secondary to YoY |
| 15 | **Product Contribution %** | SKU's share of the total | SKU Net Revenue ÷ Total Net Revenue (same filters) | In DAX this needs `ALL`/`ALLSELECTED` on the product dimension |
| 16 | **Top 20% SKU Revenue Share** | Product concentration | Net revenue of top 20% SKUs by revenue ÷ Total | Pareto check |
| 17 | **Country Contribution %** | Market share of our revenue | Country Net Revenue ÷ Total Net Revenue | "Share of *our* revenue", **not** market share |
| 18 | **International Revenue %** | Home-market dependence | Non-UK Net Revenue ÷ Total | |
| 19 | **Top 10 Customer Share %** | Account concentration | Net revenue of top 10 identified accounts ÷ Total identified net revenue | Key-account risk |
| 20 | **New Customers** | Acquisition | Identified accounts whose first-ever purchase falls in the period | First purchase in Dec 2009 is partly "new to the data", not truly new. Note it |
| 21 | **Repeat Customer Rate %** | Loyalty | Accounts with ≥2 distinct order dates (or invoices) ÷ Active Customers | Define the window (whole period vs rolling 12 months) in Phase 2 |
| 22 | **Lapsed Accounts** | Churn signal | Accounts active in the prior 6 months with no order in the latest 3 months | Thresholds are an assumption; test sensitivity |
| 23 | **Active SKUs** | Range breadth | Distinct product StockCodes with ≥1 sales line | |

**What Nespresso would add that we cannot:** Gross margin, sell-out, numeric/weighted distribution, market share (Nielsen/GfK), promo ROI, forecast accuracy vs OP. We list them so the interviewer sees you know them.

---

## 6. What this dataset can and cannot answer

### It can answer
- Revenue, units, orders, AOV, ASP by day/month/year, product, country and customer.
- Year-over-year growth for Dec 2009 – Nov 2011 on a like-for-like basis.
- Product and account concentration (Pareto, top-N share).
- Repeat purchase, frequency, recency, cohort retention for **identified** customers.
- Cancellation and return value and rates.
- Price-volume-mix decomposition (prices are per line, so ASP is observable).

### It cannot answer (and we must say so)
| Question | Why not | What we do instead |
|---|---|---|
| Profit, gross margin, profitability | No cost data | Report revenue only. Label clearly |
| Performance vs plan / OP / budget | No targets in the data | Compare with last year |
| Market share | No market totals | "Contribution to our revenue" |
| Promotion or campaign effect | No promo flags | Out of scope; mention as a next step |
| Why customers left | No CRM or survey data | Identify *who* lapsed, not *why* |
| Customer type (wholesale vs consumer) | Not labelled | Possible proxy: order size. Must be labelled as an assumption |
| Product category | Only free-text descriptions | Optional keyword-based grouping, documented as approximate |
| Full customer view | A large share of lines has no Customer ID | Show the Unidentified Revenue % KPI so users see the coverage |
| December 2011 performance | Data stops on 9 Dec 2011 | Exclude or compare like-for-like |

### Data risks already spotted (to investigate properly in Phase 2)
I checked the file only at a high level to make sure this framework is realistic:
- The workbook has **two sheets** ("Year 2009-2010" and "Year 2010-2011"). **Check carefully how they join at the boundary before stacking them.** There is a trap there.
- Both sheets contain cancellation invoices (`C…`), negative quantities, blank Customer IDs, exact duplicate rows, and non-product StockCodes (e.g. `POST`, `M`, `D`, `AMAZONFEE`, `ADJUST`).
- One country dominates the rows, so "total" numbers will mostly describe that market. Expect to present UK and international separately.

No business findings are claimed here. Numbers come in Phase 2 onwards.

---

## 7. Dashboard scope (preview only; designed in Phase 7)

1. **Executive Commercial Overview**: Net revenue, YoY, returns, customers, AOV, the growth driver tree, top risks.
2. **Product Performance**: SKU ranking, Pareto, movers vs LY, return-rate outliers.
3. **Market Performance**: country contribution, growth, UK vs international, expansion candidates.
4. **Customer Insights**: account scorecard, new vs returning, repeat rate, cohorts, lapsed accounts.

---

## 8. Interview questions for this phase

1. Why did you define Net Revenue rather than just summing Quantity × Price?
2. Your dataset has no costs. A stakeholder asks for the most profitable product. What do you say?
3. Why exclude blank Customer IDs from customer counts but keep them in revenue?
4. How would you compare December 2011 with December 2010 fairly?
5. "Country contribution" vs "market share": what is the difference?
6. How does this project relate to a Machine Partners role where data comes from partners, OEMs and Nielsen?
7. Which KPI here would you challenge if the Finance team disagreed with your number, and how would you reconcile it?

Write your own answers in your notes. We will refine them together.
