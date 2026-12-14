# Data-Quality Report

**Project:** Commercial Performance Intelligence Dashboard
**Source:** Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D (CC BY 4.0)
**Produced by:** `src/cleaning.py` (log: `data/processed/cleaning_log.csv`, removed rows: `data/processed/excluded_lines.csv`)

---

## 1. Summary

| | Rows | Line value (Quantity × Price, GBP) |
|---|---:|---:|
| Raw workbook (2 sheets stacked) | 1,067,371 | £19,287,250.57 |
| Removed by cleaning rules | 40,725 | £15,402.60 |
| **Clean fact table** | **1,026,646** | **£19,271,847.97** |

Rows and value reconcile exactly (asserted in code). The removed value is small because removals include both positive and negative lines. The gross amounts behind them are much larger (for example £377k of duplicated December sales, -£222k of marketplace fees).

**Revenue, not profit.** The source has no cost of goods, so no margin or profitability figure is produced anywhere in this project.

## 2. Issues found and how each was treated

| # | Issue | Rows | Value | Business impact if ignored | Treatment |
|---|---|---:|---:|---|---|
| 1 | **Sheet overlap.** "Year 2010-2011" repeats 1-9 Dec 2010, which is already in "Year 2009-2010". The 22,523 rows are identical (verified row by row in code). | 22,523 | £377,488 | December 2010 revenue overstated by about 50%; YoY for December wrong | Sheet 2's copy removed after an `assert` proves equality |
| 2 | **Exact duplicate lines** within a sheet (all 8 fields identical) | 11,812 | £54,228 | Revenue and units slightly overstated | Removed, first kept. **Assumption:** system duplication. A customer can legitimately scan the same item twice, so this is documented, not hidden |
| 3 | **Marketplace fees** (`AMAZONFEE`) | 36 | -£221,521 | Would look like negative sales | Excluded: a cost, not revenue |
| 4 | **Bad-debt adjustments** (`B`, invoices starting `A`) | 6 | -£147,614 | Accounting write-offs distort monthly revenue | Excluded |
| 5 | **Bank charges, charity commission** | 116 | -£43,416 | Costs shown as negative sales | Excluded |
| 6 | **Samples, test products, gift vouchers, unclassified (`PADS`)** | 238 | -£4,138 | Noise in product rankings | Excluded. Vouchers are a liability until redeemed |
| 7 | **Stock write-offs**: negative quantity on normal invoices, price 0, no customer ("damaged", "lost", "check") | 3,392 | £0 | No revenue effect, but would understate **units** by 569k | Excluded: inventory adjustments, not customer returns |
| 8 | **Zero / negative price** on remaining lines | 2,595 | £0 | Inflate line and unit counts | Excluded |
| 9 | **Cancellation with positive quantity** | 1 | £374 | Contradictory | Excluded |
| 10 | **Order-entry errors**: very large sales reversed within 24h by the same customer (80,995 and 74,215 units; a £38,970 order credited through a manual line) | 6 | £0 net | Gross Sales inflated by £284k and return rate distorted in Jan and Jun 2011 and Dec 2011 | Both legs removed. Rule: sale ≥ £5,000, same customer, same value, reversed within 24h |
| 11 | **Missing Customer ID** | 22.8% of raw lines; 13.6% of clean net revenue | | Customer KPIs cover only part of the business | **Kept** as customer `Unknown`. Counted in revenue, never in customer counts. Shown as KPI "Unidentified Revenue %" |
| 12 | **Cancellations (C invoices)** | 17,912 product lines | -£471k over the period | Ignoring them overstates revenue | **Kept** as `Return` lines with negative value, booked in the month of cancellation |
| 13 | **Postage, carriage, discounts, manual adjustments** | | £383k net over the period | Mixed into product revenue they distort product and price KPIs | Kept in the fact table with their own `line_category`. Excluded from product KPIs, reported in the reconciliation |
| 14 | **One StockCode, many descriptions** (1,232 codes) | | | Product names change between reports | Master rule: most frequent UPPER-CASE description on sale lines |
| 15 | **One customer, several countries** (13 customers) | | | Customer counted in two markets | Market analysis uses the invoice country. The customer dimension holds a `primary_country` (most frequent) |
| 16 | **Partial periods**: data starts 1 Dec 2009 and ends 9 Dec 2011 | | | Calendar-year YoY would compare 12 months with 1 month | Fiscal year December to November. FY2010 and FY2011 are full years. December comparisons are like-for-like (days 1-9) |
| 17 | **Country labels**: `EIRE`, `RSA`, `European Community`, `Unspecified` | | | Confusing labels in visuals | Display names and regions added in `dim_country`. Raw value kept as the key |

## 3. Rules that are judgment calls (say these out loud in an interview)

1. **Duplicates are removed.** The alternative (keep them) changes revenue by 0.3%. The conclusion doesn't change either way, but the rule is documented.
2. **Returns are booked in the month they happen**, not matched to the original sale. Most cancellations do not quote the original invoice, so matching would be guesswork. Effect: a month with many returns of earlier orders looks weaker.
3. **Order-entry errors are removed** using an objective rule rather than a hand-picked list, so the rule can be re-run on new data.
4. **Postage is not product revenue.** Finance may want it in "total sales". The measure `Total Invoiced (Reconciliation)` shows both.
5. **Customer segments are rule-based** (recency and frequency thresholds). Thresholds are assumptions. Test sensitivity before using them for targeting.

## 4. Automated checks in the pipeline

The pipeline stops (assertion error) instead of exporting bad data if any of these fail:
- Overlap rows identical between sheets
- `sales_line_id` unique
- Every fact key exists in its dimension (product, customer, country)
- All Sale lines positive, all Return lines negative
- Raw rows minus removed rows equals clean rows

## 5. Validation across tools

The same KPIs were calculated three ways and agree:

| KPI (FY2011) | Python (`kpi_reference.py`) | SQL (`commercial_analysis.sql`) |
|---|---:|---:|
| Net Revenue | £9,291,949 | £9,291,949 |
| Net Revenue YoY | +1.5% | +1.5% |
| Active Customers | 4,292 | 4,292 |
| Average Order Value | £502.06 | £502.06 |
| Unidentified Revenue % | 15.1% | 15.1% |
| Repeat Customer Rate | 63.9% | 63.9% |
| Top 20% SKU share | 77.8% | 77.8% |

Power BI: compare the cards on each page (FY2011 selected) with `reports/kpi_reference.csv`. See `docs/04_data_model_and_dax.md`, section 6.
