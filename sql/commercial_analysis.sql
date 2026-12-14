/* =============================================================================
   Commercial Performance Intelligence: commercial analysis queries (MySQL 8.0)
   -----------------------------------------------------------------------------
   Prerequisite: sql/00_schema_and_load.sql
   Conventions used in every query
     - Net Revenue      = product sale lines + product return lines (returns are negative).
                          Postage, discounts and manual adjustments are reported separately (Q11).
     - Gross Sales      = product sale lines only.
     - Customers        = identified customers only (customer_id <> 'Unknown').
     - Fiscal year      = December to November. FY2010 and FY2011 are full 12-month years;
                          FY2012 contains only 1-9 Dec 2011 and is excluded from YoY.
     - Revenue is not profit: the source has no cost data.
   ============================================================================= */
USE commercial_bi;

/* -----------------------------------------------------------------------------
   Q1. Monthly commercial trend
   Purpose: the monthly pulse for the Commercial Director. Shows whether growth comes
   from more orders, more customers or bigger orders, and how much is lost to returns.
   Techniques: CTE, conditional aggregation, LAG window for month-on-month.
   ----------------------------------------------------------------------------- */
WITH monthly AS (
    SELECT d.month_start,
           SUM(CASE WHEN f.txn_type = 'Sale'   THEN f.line_value ELSE 0 END)  AS gross_sales,
           -SUM(CASE WHEN f.txn_type = 'Return' THEN f.line_value ELSE 0 END) AS returns_value,
           SUM(f.line_value)                                                   AS net_revenue,
           COUNT(DISTINCT CASE WHEN f.txn_type = 'Sale' THEN f.invoice_no END) AS orders,
           COUNT(DISTINCT CASE WHEN f.txn_type = 'Sale' AND f.is_identified_customer
                               THEN f.customer_id END)                         AS active_customers
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product'
    GROUP BY d.month_start
)
SELECT month_start,
       ROUND(gross_sales, 0)                                  AS gross_sales,
       ROUND(returns_value, 0)                                AS returns_value,
       ROUND(net_revenue, 0)                                  AS net_revenue,
       ROUND(100 * returns_value / gross_sales, 2)            AS return_rate_pct,
       orders,
       active_customers,
       ROUND(gross_sales / orders, 2)                         AS avg_order_value,
       ROUND(100 * (net_revenue / LAG(net_revenue) OVER (ORDER BY month_start) - 1), 1) AS net_mom_pct
FROM monthly
ORDER BY month_start;


/* -----------------------------------------------------------------------------
   Q2a. Year-over-year by fiscal year, with the growth driver tree
   Purpose: "Did we grow, and why?" Net Revenue is broken into
   Customers x Orders per Customer x Average Order Value, plus units and price.
   Only full fiscal years are compared (like-for-like).
   ----------------------------------------------------------------------------- */
WITH fy AS (
    SELECT d.fiscal_year,
           SUM(f.line_value)                                                          AS net_revenue,
           SUM(CASE WHEN f.txn_type = 'Sale' THEN f.line_value END)                   AS gross_sales,
           SUM(CASE WHEN f.txn_type = 'Sale' THEN f.quantity END)                     AS gross_units,
           COUNT(DISTINCT CASE WHEN f.txn_type = 'Sale' THEN f.invoice_no END)        AS orders,
           COUNT(DISTINCT CASE WHEN f.txn_type = 'Sale' AND f.is_identified_customer
                               THEN f.customer_id END)                                AS customers,
           COUNT(DISTINCT CASE WHEN f.txn_type = 'Sale' AND f.is_identified_customer
                               THEN f.invoice_no END)                                 AS identified_orders,
           SUM(CASE WHEN NOT f.is_identified_customer THEN f.line_value ELSE 0 END)   AS unidentified_net
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND d.fiscal_year IN (2010, 2011)
    GROUP BY d.fiscal_year
), kpi AS (
    SELECT fiscal_year, net_revenue, gross_sales, gross_units, orders, customers,
           identified_orders / customers           AS orders_per_customer,
           gross_sales / orders                    AS avg_order_value,
           gross_sales / gross_units               AS avg_selling_price,
           100 * unidentified_net / net_revenue    AS unidentified_revenue_pct
    FROM fy
)
SELECT fiscal_year,
       ROUND(net_revenue, 0)                    AS net_revenue,
       ROUND(100 * (net_revenue / LAG(net_revenue) OVER w - 1), 1)               AS net_yoy_pct,
       customers,
       ROUND(100 * (customers / LAG(customers) OVER w - 1), 1)                   AS customers_yoy_pct,
       ROUND(orders_per_customer, 2)            AS orders_per_customer,
       ROUND(100 * (orders_per_customer / LAG(orders_per_customer) OVER w - 1), 1) AS freq_yoy_pct,
       ROUND(avg_order_value, 2)                AS avg_order_value,
       ROUND(100 * (avg_order_value / LAG(avg_order_value) OVER w - 1), 1)       AS aov_yoy_pct,
       gross_units,
       ROUND(100 * (gross_units / LAG(gross_units) OVER w - 1), 1)               AS units_yoy_pct,
       ROUND(avg_selling_price, 3)              AS avg_selling_price,
       ROUND(100 * (avg_selling_price / LAG(avg_selling_price) OVER w - 1), 1)   AS asp_yoy_pct,
       ROUND(unidentified_revenue_pct, 1)       AS unidentified_revenue_pct
FROM kpi
WINDOW w AS (ORDER BY fiscal_year)
ORDER BY fiscal_year;


/* -----------------------------------------------------------------------------
   Q2b. Same month last year
   Purpose: month-level YoY to separate seasonality from real change.
   December 2011 is compared on a like-for-like basis (days 1-9 in both years).
   Technique: self-join on a 12-month offset.
   ----------------------------------------------------------------------------- */
WITH m_lfl AS (   -- December figures restricted to days 1-9 so every December is comparable
    SELECT DATE(d.month_start) AS month_start, SUM(f.line_value) AS net_revenue_lfl
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND (d.month_no <> 12 OR DAY(f.invoice_date) <= 9)
    GROUP BY d.month_start
)
SELECT cur.month_start,
       ROUND(cur.net_revenue_lfl, 0)                                   AS net_revenue,
       ROUND(prev.net_revenue_lfl, 0)                                  AS net_revenue_ly,
       ROUND(100 * (cur.net_revenue_lfl / prev.net_revenue_lfl - 1), 1) AS yoy_pct,
       CASE WHEN MONTH(cur.month_start) = 12 THEN 'Dec 1-9 only (like-for-like)' ELSE 'Full month' END AS basis
FROM m_lfl cur
JOIN m_lfl prev ON prev.month_start = cur.month_start - INTERVAL 12 MONTH
ORDER BY cur.month_start;


/* -----------------------------------------------------------------------------
   Q3. Country contribution, growth and rank (FY2011 vs FY2010)
   Purpose: where the revenue comes from, how dependent we are on the home market,
   and which markets grow or decline. "Share" is share of OUR revenue, not market share.
   Techniques: conditional aggregation, RANK, running SUM for cumulative share.
   ----------------------------------------------------------------------------- */
WITH c AS (
    SELECT f.country,
           SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END) AS net_fy11,
           SUM(CASE WHEN d.fiscal_year = 2010 THEN f.line_value ELSE 0 END) AS net_fy10,
           COUNT(DISTINCT CASE WHEN d.fiscal_year = 2011 AND f.is_identified_customer
                               AND f.txn_type = 'Sale' THEN f.customer_id END) AS customers_fy11
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND d.fiscal_year IN (2010, 2011)
    GROUP BY f.country
)
SELECT RANK() OVER (ORDER BY c.net_fy11 DESC)                               AS rnk,
       k.country_name, k.region,
       ROUND(c.net_fy11, 0)                                                  AS net_fy11,
       ROUND(c.net_fy10, 0)                                                  AS net_fy10,
       ROUND(100 * (c.net_fy11 / NULLIF(c.net_fy10, 0) - 1), 1)              AS yoy_pct,
       ROUND(100 * c.net_fy11 / SUM(c.net_fy11) OVER (), 2)                  AS share_pct,
       ROUND(100 * SUM(c.net_fy11) OVER (ORDER BY c.net_fy11 DESC
                                          ROWS UNBOUNDED PRECEDING)
                 / SUM(c.net_fy11) OVER (), 1)                               AS cumulative_share_pct,
       c.customers_fy11,
       ROUND(c.net_fy11 / NULLIF(c.customers_fy11, 0), 0)                    AS net_per_customer
FROM c JOIN dim_country k ON k.country = c.country
ORDER BY rnk;

-- Q3b. Home vs international view by region
SELECT k.region,
       ROUND(SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END), 0) AS net_fy11,
       ROUND(SUM(CASE WHEN d.fiscal_year = 2010 THEN f.line_value ELSE 0 END), 0) AS net_fy10,
       ROUND(100 * (SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END)
                  / SUM(CASE WHEN d.fiscal_year = 2010 THEN f.line_value ELSE 0 END) - 1), 1) AS yoy_pct,
       ROUND(100 * SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END)
                 / SUM(SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END)) OVER (), 1) AS share_fy11_pct
FROM fact_sales f
JOIN dim_date d    ON d.date_key = f.invoice_date
JOIN dim_country k ON k.country = f.country
WHERE f.line_category = 'Product' AND d.fiscal_year IN (2010, 2011)
GROUP BY k.region
ORDER BY net_fy11 DESC;


/* -----------------------------------------------------------------------------
   Q4. Product ranking: top 25 SKUs in FY2011, with growth and rank inside their group
   Purpose: the category manager's "who carries the business" list.
   Techniques: DENSE_RANK overall and PARTITION BY product group.
   ----------------------------------------------------------------------------- */
WITH p AS (
    SELECT f.stock_code,
           SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END)  AS net_fy11,
           SUM(CASE WHEN d.fiscal_year = 2010 THEN f.line_value ELSE 0 END)  AS net_fy10,
           SUM(CASE WHEN d.fiscal_year = 2011 THEN f.quantity ELSE 0 END)    AS units_fy11,
           -SUM(CASE WHEN d.fiscal_year = 2011 AND f.txn_type = 'Return' THEN f.line_value ELSE 0 END) AS returns_fy11
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND d.fiscal_year IN (2010, 2011)
    GROUP BY f.stock_code
), ranked AS (
    SELECT p.*, pr.product_description, pr.product_group,
           DENSE_RANK() OVER (ORDER BY p.net_fy11 DESC)                              AS overall_rank,
           DENSE_RANK() OVER (PARTITION BY pr.product_group ORDER BY p.net_fy11 DESC) AS rank_in_group,
           100 * p.net_fy11 / SUM(p.net_fy11) OVER ()                                AS contribution_pct
    FROM p JOIN dim_product pr ON pr.stock_code = p.stock_code
)
SELECT overall_rank, stock_code, product_description, product_group, rank_in_group,
       ROUND(net_fy11, 0) AS net_fy11, ROUND(net_fy10, 0) AS net_fy10,
       ROUND(100 * (net_fy11 / NULLIF(net_fy10, 0) - 1), 1) AS yoy_pct,
       units_fy11,
       ROUND(contribution_pct, 2) AS contribution_pct,
       ROUND(100 * returns_fy11 / NULLIF(net_fy11 + returns_fy11, 0), 1) AS return_rate_pct
FROM ranked
WHERE overall_rank <= 25
ORDER BY overall_rank;


/* -----------------------------------------------------------------------------
   Q5. Product revenue concentration (Pareto / ABC), FY2011
   Purpose: how many SKUs make 80% of revenue? Supports range rationalisation and
   stock-priority decisions (protect A items, review the C tail).
   ----------------------------------------------------------------------------- */
WITH p AS (
    SELECT f.stock_code, SUM(f.line_value) AS net
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND d.fiscal_year = 2011
    GROUP BY f.stock_code
    HAVING SUM(f.line_value) > 0
), cum AS (
    SELECT stock_code, net,
           ROW_NUMBER() OVER (ORDER BY net DESC)                                            AS rn,
           COUNT(*)    OVER ()                                                              AS n_skus,
           SUM(net)    OVER (ORDER BY net DESC ROWS UNBOUNDED PRECEDING) / SUM(net) OVER () AS cum_share
    FROM p
), abc AS (
    SELECT *, CASE WHEN cum_share <= 0.80 THEN 'A' WHEN cum_share <= 0.95 THEN 'B' ELSE 'C' END AS abc_class
    FROM cum
)
SELECT abc_class,
       COUNT(*)                                       AS skus,
       ROUND(100 * COUNT(*) / MAX(n_skus), 1)         AS pct_of_skus,
       ROUND(SUM(net), 0)                             AS net_revenue,
       ROUND(100 * SUM(net) / SUM(SUM(net)) OVER (), 1) AS pct_of_revenue
FROM abc
GROUP BY abc_class
ORDER BY abc_class;

-- Q5b. Concentration checkpoints: share of revenue from the top 10, top 100 and top 20% of SKUs
WITH p AS (
    SELECT f.stock_code, SUM(f.line_value) AS net
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND d.fiscal_year = 2011
    GROUP BY f.stock_code
), r AS (
    SELECT net, ROW_NUMBER() OVER (ORDER BY net DESC) AS rn,
           SUM(CASE WHEN net > 0 THEN 1 ELSE 0 END) OVER () AS n_selling
    FROM p
)
SELECT ROUND(100 * SUM(CASE WHEN rn <= 10  THEN net END) / SUM(net), 1)              AS top10_share_pct,
       ROUND(100 * SUM(CASE WHEN rn <= 100 THEN net END) / SUM(net), 1)              AS top100_share_pct,
       ROUND(100 * SUM(CASE WHEN rn <= FLOOR(0.2 * n_selling) THEN net END) / SUM(net), 1) AS top20pct_skus_share_pct,
       MAX(n_selling) AS selling_skus
FROM r;


/* -----------------------------------------------------------------------------
   Q6. Customer purchasing behaviour (identified customers, FY2011)
   Purpose: how do accounts buy? Distribution of order frequency and value,
   which tells Sales where to focus (a few big accounts vs many small ones).
   ----------------------------------------------------------------------------- */
WITH c AS (
    SELECT f.customer_id,
           COUNT(DISTINCT CASE WHEN f.txn_type = 'Sale' THEN f.invoice_no END) AS orders,
           SUM(f.line_value)                                                   AS net_revenue
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND f.is_identified_customer AND d.fiscal_year = 2011
    GROUP BY f.customer_id
    HAVING orders > 0
), banded AS (
    SELECT *, CASE WHEN orders = 1 THEN '1 order'
                   WHEN orders BETWEEN 2 AND 3 THEN '2-3 orders'
                   WHEN orders BETWEEN 4 AND 9 THEN '4-9 orders'
                   ELSE '10+ orders' END AS frequency_band
    FROM c
)
SELECT frequency_band,
       COUNT(*)                                          AS customers,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)  AS pct_customers,
       ROUND(SUM(net_revenue), 0)                        AS net_revenue,
       ROUND(100 * SUM(net_revenue) / SUM(SUM(net_revenue)) OVER (), 1) AS pct_revenue,
       ROUND(AVG(net_revenue), 0)                        AS avg_revenue_per_customer
FROM banded
GROUP BY frequency_band
ORDER BY MIN(orders);

-- Q6b. Customer concentration: share of identified revenue from the top 10 and top 1% of accounts
WITH c AS (
    SELECT f.customer_id, SUM(f.line_value) AS net
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND f.is_identified_customer AND d.fiscal_year = 2011
    GROUP BY f.customer_id
), r AS (SELECT net, ROW_NUMBER() OVER (ORDER BY net DESC) AS rn, COUNT(*) OVER () AS n FROM c)
SELECT MAX(n) AS customers,
       ROUND(100 * SUM(CASE WHEN rn <= 10 THEN net END) / SUM(net), 1)            AS top10_share_pct,
       ROUND(100 * SUM(CASE WHEN rn <= FLOOR(0.01 * n) THEN net END) / SUM(net), 1) AS top1pct_share_pct,
       ROUND(100 * SUM(CASE WHEN rn <= FLOOR(0.20 * n) THEN net END) / SUM(net), 1) AS top20pct_share_pct
FROM r;

-- Q6c. Days between consecutive orders (purchase cycle), identified customers, all periods
WITH o AS (
    SELECT customer_id, invoice_no, MIN(invoice_date) AS order_date
    FROM fact_sales
    WHERE line_category = 'Product' AND txn_type = 'Sale' AND is_identified_customer
    GROUP BY customer_id, invoice_no
), gaps AS (
    SELECT customer_id,
           DATEDIFF(order_date, LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, invoice_no)) AS gap_days
    FROM o
)
SELECT COUNT(gap_days)                    AS repeat_orders,
       ROUND(AVG(gap_days), 1)            AS avg_days_between_orders,
       SUM(gap_days = 0)                  AS same_day_reorders,
       SUM(gap_days BETWEEN 1 AND 30)     AS within_30_days,
       SUM(gap_days BETWEEN 31 AND 90)    AS within_31_90_days,
       SUM(gap_days > 90)                 AS over_90_days
FROM gaps;


/* -----------------------------------------------------------------------------
   Q7. Repeat purchase and retention
   Q7a: repeat rate by fiscal year, and FY2010 -> FY2011 retention.
   Purpose: are we keeping accounts? Retained accounts are the base of next year's plan.
   ----------------------------------------------------------------------------- */
WITH cy AS (
    SELECT f.customer_id, d.fiscal_year, COUNT(DISTINCT f.invoice_no) AS orders
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND f.txn_type = 'Sale' AND f.is_identified_customer
      AND d.fiscal_year IN (2010, 2011)
    GROUP BY f.customer_id, d.fiscal_year
)
SELECT y.fiscal_year,
       COUNT(*)                                        AS active_customers,
       ROUND(100 * AVG(y.orders >= 2), 1)              AS repeat_rate_pct,
       SUM(prev.customer_id IS NOT NULL)               AS retained_from_prior_fy,
       SUM(prev.customer_id IS NULL)                   AS new_or_reactivated,
       ROUND(100 * SUM(prev.customer_id IS NOT NULL)
             / NULLIF((SELECT COUNT(*) FROM cy c2 WHERE c2.fiscal_year = y.fiscal_year - 1), 0), 1)
                                                       AS retention_rate_pct
FROM cy y
LEFT JOIN cy prev ON prev.customer_id = y.customer_id AND prev.fiscal_year = y.fiscal_year - 1
GROUP BY y.fiscal_year
ORDER BY y.fiscal_year;

-- Q7b. Monthly cohort retention: % of each acquisition cohort buying again N months later.
-- Note: the Dec 2009 cohort includes existing customers seen for the first time in the data.
WITH first_m AS (
    SELECT customer_id, DATE(cohort_month) AS cohort_month FROM dim_customer
    WHERE is_identified AND cohort_month IS NOT NULL
), act AS (
    SELECT DISTINCT f.customer_id, DATE(d.month_start) AS active_month
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND f.txn_type = 'Sale' AND f.is_identified_customer
), grid AS (
    SELECT fm.cohort_month, TIMESTAMPDIFF(MONTH, fm.cohort_month, a.active_month) AS months_since,
           COUNT(DISTINCT a.customer_id) AS customers
    FROM first_m fm JOIN act a ON a.customer_id = fm.customer_id
    GROUP BY fm.cohort_month, months_since
)
SELECT cohort_month,
       MAX(CASE WHEN months_since = 0  THEN customers END) AS cohort_size,
       ROUND(100 * MAX(CASE WHEN months_since = 1  THEN customers END) / MAX(CASE WHEN months_since = 0 THEN customers END), 1) AS m1_pct,
       ROUND(100 * MAX(CASE WHEN months_since = 3  THEN customers END) / MAX(CASE WHEN months_since = 0 THEN customers END), 1) AS m3_pct,
       ROUND(100 * MAX(CASE WHEN months_since = 6  THEN customers END) / MAX(CASE WHEN months_since = 0 THEN customers END), 1) AS m6_pct,
       ROUND(100 * MAX(CASE WHEN months_since = 12 THEN customers END) / MAX(CASE WHEN months_since = 0 THEN customers END), 1) AS m12_pct
FROM grid
GROUP BY cohort_month
ORDER BY cohort_month;


/* -----------------------------------------------------------------------------
   Q8. What changed revenue between FY2010 and FY2011? (price-volume-mix bridge)
   Purpose: the diagnostic question behind every performance review.
   For SKUs sold in both years:  volume effect = (Q11 - Q10) x P10,  price effect = (P11 - P10) x Q11.
   SKUs sold in only one year are shown as new / discontinued range.
   Gross sales are used because returns are not linked to their original sale.
   ----------------------------------------------------------------------------- */
WITH s AS (
    SELECT f.stock_code, d.fiscal_year, SUM(f.quantity) AS q, SUM(f.line_value) AS v
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND f.txn_type = 'Sale' AND d.fiscal_year IN (2010, 2011)
    GROUP BY f.stock_code, d.fiscal_year
), w AS (
    SELECT stock_code,
           SUM(CASE WHEN fiscal_year = 2010 THEN q END) AS q0, SUM(CASE WHEN fiscal_year = 2010 THEN v END) AS v0,
           SUM(CASE WHEN fiscal_year = 2011 THEN q END) AS q1, SUM(CASE WHEN fiscal_year = 2011 THEN v END) AS v1
    FROM s GROUP BY stock_code
)
SELECT 'FY2010 gross sales'          AS bridge_step, ROUND(SUM(v0), 0) AS value FROM w
UNION ALL
SELECT 'Volume (continuing SKUs)', ROUND(SUM((q1 - q0) * (v0 / q0)), 0) FROM w WHERE q0 > 0 AND q1 > 0
UNION ALL
SELECT 'Price (continuing SKUs)',  ROUND(SUM((v1 / q1 - v0 / q0) * q1), 0) FROM w WHERE q0 > 0 AND q1 > 0
UNION ALL
SELECT 'New SKUs (sold only in FY2011)',        ROUND(SUM(v1), 0)  FROM w WHERE q0 IS NULL
UNION ALL
SELECT 'Discontinued SKUs (sold only in FY2010)', ROUND(-SUM(v0), 0) FROM w WHERE q1 IS NULL
UNION ALL
SELECT 'FY2011 gross sales',         ROUND(SUM(v1), 0) FROM w;


/* -----------------------------------------------------------------------------
   Q9. Growing and declining accounts (FY2011 vs FY2010)
   Purpose: input for account reviews. Which top accounts are slipping?
   ----------------------------------------------------------------------------- */
WITH a AS (
    SELECT f.customer_id,
           SUM(CASE WHEN d.fiscal_year = 2011 THEN f.line_value ELSE 0 END) AS net_fy11,
           SUM(CASE WHEN d.fiscal_year = 2010 THEN f.line_value ELSE 0 END) AS net_fy10
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
    WHERE f.line_category = 'Product' AND f.is_identified_customer AND d.fiscal_year IN (2010, 2011)
    GROUP BY f.customer_id
)
SELECT a.customer_id, c.primary_country,
       ROUND(a.net_fy10, 0) AS net_fy10, ROUND(a.net_fy11, 0) AS net_fy11,
       ROUND(a.net_fy11 - a.net_fy10, 0) AS change_value,
       CASE WHEN a.net_fy11 - a.net_fy10 < 0 THEN 'Declining' ELSE 'Growing' END AS direction
FROM a JOIN dim_customer c ON c.customer_id = a.customer_id
WHERE a.net_fy10 >= 10000           -- accounts that mattered last year
ORDER BY change_value
LIMIT 15;


/* -----------------------------------------------------------------------------
   Q10. At-risk accounts: valuable customers who have gone quiet
   Purpose: a call list for Sales. Customers active in Jun-Aug 2011 (the 3 months
   before the last 3) with no order in Sep-Nov 2011, the peak season.
   ----------------------------------------------------------------------------- */
WITH recent AS (
    SELECT customer_id,
           SUM(CASE WHEN invoice_date BETWEEN '2011-06-01' AND '2011-08-31' THEN line_value ELSE 0 END) AS net_prior_3m,
           SUM(CASE WHEN invoice_date BETWEEN '2011-09-01' AND '2011-11-30' THEN line_value ELSE 0 END) AS net_last_3m,
           MAX(invoice_date) AS last_order
    FROM fact_sales
    WHERE line_category = 'Product' AND is_identified_customer AND txn_type = 'Sale'
      AND invoice_date BETWEEN '2011-06-01' AND '2011-11-30'
    GROUP BY customer_id
)
SELECT r.customer_id, c.primary_country, c.lifetime_orders,
       ROUND(c.lifetime_net_revenue, 0) AS lifetime_net_revenue,
       ROUND(r.net_prior_3m, 0)          AS net_jun_aug_2011,
       r.last_order
FROM recent r JOIN dim_customer c ON c.customer_id = r.customer_id
WHERE r.net_prior_3m > 0 AND r.net_last_3m = 0
ORDER BY c.lifetime_net_revenue DESC
LIMIT 20;


/* -----------------------------------------------------------------------------
   Q11. Revenue reconciliation (KPI stewardship)
   Purpose: show Finance how product Net Revenue relates to everything invoiced.
   Postage, discounts and manual adjustments are real customer-facing lines but are
   not product revenue, so they are reported here and kept out of product KPIs.
   ----------------------------------------------------------------------------- */
SELECT d.fiscal_year, f.line_category, f.txn_type,
       COUNT(*) AS line_count, ROUND(SUM(f.line_value), 0) AS line_value_total
FROM fact_sales f JOIN dim_date d ON d.date_key = f.invoice_date
GROUP BY d.fiscal_year, f.line_category, f.txn_type
ORDER BY d.fiscal_year, f.line_category, f.txn_type;
