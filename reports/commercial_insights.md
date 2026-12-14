# Phase 8: Commercial Insights

**Scope:** FY2011 (Dec 2010 to Nov 2011) compared with FY2010 (Dec 2009 to Nov 2010), product lines only, net of returns, GBP.
**Evidence:** `reports/sql_results.txt` (MySQL 8), `reports/kpi_reference.csv` (Python), charts in `reports/figures/`.
**Important:** this is a UK online giftware wholesaler's data (UCI Online Retail II), not Nestlé data. Everything below is **revenue**. The data has no costs, so nothing here says which products, markets or customers are profitable.

---

## Executive summary

1. **Growth is thin (+1.5%) and is not volume growth.** Units fell 8%. Revenue held up because new, higher-priced products replaced older ones. Prices on continuing products did not rise.
2. **All of the growth sits in revenue we cannot attribute to a customer.** Identified-customer revenue fell 2.5%. Unidentified revenue grew 32%. This is both a commercial question and a data-capture problem.
3. **The business is concentrated in three ways:** 84% UK, 37% of the year in Sep-Nov, and 43 accounts (top 1%) delivering 30% of identified revenue.
4. **International growth is real in France and Germany but fragile elsewhere.** Netherlands, Australia and Ireland are effectively one or two accounts each.
5. **620 accounts went quiet during the FY2011 peak season.** They spent £262k in Jun-Aug 2011, then nothing in Sep-Nov. That's a concrete call list.

---

## Finding 1. Growth came from range and mix, not from selling more

| | FY2010 | FY2011 | Change |
|---|---:|---:|---:|
| Net revenue | £9.16m | £9.29m | **+1.5%** |
| Units sold (gross) | 5.63m | 5.17m | **-8.0%** |
| Average selling price | £1.67 | £1.84 | +10.1% |
| Orders | 19,743 | 18,955 | -4.0% |
| Average order value | £475.95 | £502.06 | +5.5% |

- **Observation:** revenue grew slightly while volume fell. The gross-sales bridge (`03_pvm_bridge.png`, SQL Q8) shows continuing SKUs lost **£1.00m** on volume and **£0.15m** on price. New SKUs (651 codes) added **£1.97m**, and discontinued SKUs (927 codes) removed £0.70m.
- **Evidence:** SQL Q2a, Q8. Figure 02 and 03.
- **Business implication:** the 10% rise in average selling price is a **mix effect** (new products sell at higher prices), not price increases. The existing range is losing volume. Growth depends on continually launching products that sell.
- **Recommended action:** track new-product performance as its own KPI (revenue from SKUs launched in the last 12 months). Review why continuing A-class items lost volume, for example `85123A` White Hanging Heart T-Light Holder, the #2 SKU, fell 36%.
- **Limitations / alternative explanations:** some "new" SKUs may be re-coded versions of old ones, which would move revenue from "volume" to "new range". Matching by description would test this. Price effects include customer mix (wholesale vs retail prices for the same SKU).

## Finding 2. All net growth sits in unidentified revenue

| | FY2010 | FY2011 | Change |
|---|---:|---:|---:|
| Identified-customer net revenue | £8.09m | £7.89m | **-2.5%** (-£205k) |
| Unidentified net revenue (no Customer ID) | £1.06m | £1.40m | **+32%** (+£341k) |
| Unidentified share of net revenue | 11.6% | 15.1% | +3.5 pts |
| UK identified net revenue | £6.86m | £6.47m | -5.7% |

- **Observation:** without the unidentified lines, the business shrank. The unidentified share grew from 11.6% to 15.1%, almost all in the UK.
- **Evidence:** SQL Q2a (`unidentified_revenue_pct`), Python `kpi_reference.csv`, figure 02.
- **Business implication:** two very different stories fit the data. (a) A growing guest-checkout or consumer channel that is genuinely adding revenue, or (b) existing accounts ordering without their ID being captured, which would make the customer KPIs (retention, revenue per customer) look worse than reality. Leadership should not act on customer KPIs until this is resolved.
- **Recommended action:** ask the order-system owner why Customer ID is blank and whether that changed in 2011. Make the ID mandatory for trade orders. Keep "Unidentified Revenue %" on the executive page as a data-trust KPI.
- **Limitations:** we cannot tell from this data which explanation is true. Unidentified orders are fewer but larger (1,369 orders, about £1,025 each, in FY2011), which slightly favours bulk or trade buying over individual consumers, but this is not proof.

## Finding 3. The year is decided in September to November

- **Observation:** Sep-Nov produced **37.7%** of FY2011 net revenue (36.1% in FY2010). November alone was £1.43m, almost three times April (£0.48m).
- **Evidence:** SQL Q1, figure 01.
- **Business implication:** a stock-out, a website problem or a lost key account in autumn costs more than any other quarter. It also means monthly targets must be seasonal. A flat target would show "misses" from January to August that mean nothing.
- **Recommended action:** set seasonal monthly targets. Commit stock for A-class SKUs before September. Run account reviews in July/August so trade customers place autumn orders early.
- **Limitations:** two years of data is a thin base for a seasonal profile. Christmas-themed products dominate the autumn, which is specific to a giftware business.

## Finding 4. Heavy dependence on the UK, and fragile international markets

| | FY2011 net revenue | Share | YoY |
|---|---:|---:|---:|
| United Kingdom | £7.84m | 84.4% | -0.6% |
| All other countries | £1.45m | 15.6% | +14.1% |

| Market | FY2011 | YoY | Accounts | Largest account's share |
|---|---:|---:|---:|---:|
| Netherlands | £272k | +3.5% | 9 | **98%** |
| Ireland | £252k | **-26.6%** | 3 | 48% (top two: **93%**) |
| Germany | £194k | +11.4% | 93 | 7% |
| France | £176k | **+57.8%** | 86 | 11% |
| Australia | £137k | **+366%** | 9 | **90%** |

- **Observation:** the home market was flat. International grew 14%, but the biggest international markets are one or two accounts. Australia's +£108k is almost entirely one account. Ireland's -£91k is mostly one account (-£70k).
- **Evidence:** SQL Q3, Q3b, figure 04, account split query in `reports/sql_results.txt`.
- **Business implication:** "Australia +366%" is not a market trend. It is one customer. A market plan built on it would be wrong. France and Germany are different: growth there is **broad-based**. France's active accounts doubled (43 to 86) and Germany's rose 65 to 93.
- **Recommended action:** treat Netherlands, Ireland and Australia as **key accounts** with account plans, not as markets. Invest market development in France and Germany, where growth comes from many accounts. Report "number of accounts" and "largest account share" next to every country growth figure.
- **Limitations:** country is the invoice country. Some accounts may be distributors serving other countries. No market-size data, so we can't say whether a market is under-penetrated, only that our base there is small.

## Finding 5. A small group of accounts carries the business, and some are slipping

- **Observation:** in FY2011 the top 1% of identified accounts (43) produced **30.0%** of identified net revenue, and the top 10 produced **16.8%**. Customers with 10+ orders are 8.5% of accounts but **52%** of identified revenue. Three of the largest accounts fell sharply: -£71k, -£70k (Ireland) and -£68k.
- **Evidence:** SQL Q6, Q6b, Q9, figure 05.
- **Business implication:** losing a handful of accounts would cost more than all FY2011 growth (+£136k). Key-account health is the biggest single commercial risk in the data.
- **Recommended action:** a key-account programme for the top 50 accounts: quarterly business review, account scorecard (Customer Insights page), early warning when an account's rolling 3-month revenue falls more than 25% vs last year.
- **Limitations:** declines may be planned (an account changing business model) rather than lost share. No CRM notes to say why.

## Finding 6. Retention is decent, but first-time buyers rarely become regulars

- **Observation:** 63.9% of FY2010 customers bought again in FY2011, and those retained customers produced 82.7% of FY2011 identified revenue. But 36% of FY2011 customers placed only one order and generated just 7% of revenue. Repeat rate slipped from 66.4% to 63.9%.
- **Evidence:** SQL Q7a, Q7b (cohorts), Q6, figure 05.
- **Business implication:** the base is held together by existing customers. Acquisition adds many small, one-off buyers. Converting one-order buyers into a second order is the cheapest growth lever.
- **Recommended action:** a "second order" programme: follow-up within 30 days of a first order (83% of repeat orders arrive within 90 days of the previous order, SQL Q6c), with a trade-account offer for buyers whose first order looks wholesale-sized.
- **Limitations:** customers' first purchase in Dec 2009 is just their first appearance in the data, so FY2010 "new customer" figures are inflated. Use FY2011 cohorts for acquisition analysis.

## Finding 7. 620 accounts went quiet in the peak season

- **Observation:** 620 identified accounts ordered in Jun-Aug 2011 (£262k) but placed **no order** in Sep-Nov 2011, the strongest months of the year. 242 of them had five or more lifetime orders.
- **Evidence:** SQL Q10 (top 20 listed). Customer segment "At Risk" on the Customer Insights page.
- **Business implication:** missing the peak usually means the customer bought elsewhere. This is the most actionable list in the project.
- **Recommended action:** give Sales the list, ranked by lifetime revenue, this week. Track the win-back rate.
- **Limitations:** some may be seasonal buyers who only order in summer, or may still order in December (data stops on 9 Dec 2011).

## Finding 8. Returns are low overall, with spikes worth explaining

- **Observation:** return rate (returns ÷ gross sales) was 2.4% in FY2011, down from 2.6%. Two months stand out: May 2010 (5.8%) and April 2011 (6.5%). Among top sellers, `85123A` (6.4%) and the Regency Cakestand `22423` (5.7%) have the highest return rates.
- **Evidence:** SQL Q1, Q4.
- **Business implication:** at 2.4%, returns are not a major revenue issue. But high return rates on top sellers affect customer experience and stock.
- **Recommended action:** investigate the April 2011 spike and the two SKUs with the quality or logistics team.
- **Limitations:** returns are booked when they happen, not against the original sale, so a spike can reflect earlier months' orders. "Return" includes order cancellations, not only physical returns.

---

## Opportunities, ranked by evidence strength

| # | Opportunity | Evidence strength | Size indicator |
|---|---|---|---|
| 1 | Win back the 620 accounts that missed the peak | Strong | £262k spent in the prior 3 months |
| 2 | Key-account programme for the top 50 accounts | Strong | Top 1% = 30% of identified revenue |
| 3 | Fix Customer ID capture before trusting customer KPIs | Strong (data) | 15.1% of revenue unattributed |
| 4 | Expand in France and Germany (broad-based growth) | Medium | +£84k combined, accounts +71 |
| 5 | Second-order conversion for one-time buyers | Medium | 1,550 one-order customers in FY2011 |
| 6 | New-product pipeline as a managed KPI | Medium | New SKUs = £1.97m, 21% of FY2011 gross sales |

## What this analysis cannot tell you

- **Profitability.** No cost of goods, so no margin, no contribution, no "most profitable product".
- **Market share.** No market totals.
- **Why** customers left or changed behaviour. No CRM, survey or pricing-policy data.
- **Promotion effects.** No promotion flags.
