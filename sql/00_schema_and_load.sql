/* =============================================================================
   Commercial Performance Intelligence: schema and load (MySQL 8.0)
   -----------------------------------------------------------------------------
   Loads the clean tables produced by src/cleaning.py into a star schema.
   Run from the project root:
       mysql --local-infile=1 -u <user> -p < sql/00_schema_and_load.sql
   The server must allow LOCAL INFILE:  SET GLOBAL local_infile = 1;
   ============================================================================= */

CREATE DATABASE IF NOT EXISTS commercial_bi CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE commercial_bi;

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_country;
DROP TABLE IF EXISTS dim_date;

-- ---------------------------------------------------------------- dimensions
CREATE TABLE dim_product (
    stock_code           VARCHAR(20)  PRIMARY KEY,
    line_category        VARCHAR(30)  NOT NULL,   -- Product / Postage & Carriage / Discount / Manual Adjustment
    product_description  VARCHAR(255) NOT NULL,
    product_group        VARCHAR(40)  NOT NULL,   -- keyword-based, approximate
    first_sold_date      DATE NULL,
    last_sold_date       DATE NULL,
    abc_class            VARCHAR(3)   NOT NULL    -- A = top 80% of revenue, B = next 15%, C = rest
);

CREATE TABLE dim_country (
    country       VARCHAR(60) PRIMARY KEY,
    country_name  VARCHAR(80) NOT NULL,
    region        VARCHAR(30) NOT NULL,
    is_domestic   BOOLEAN     NOT NULL
);

CREATE TABLE dim_customer (
    customer_id           VARCHAR(10) PRIMARY KEY,  -- 'Unknown' = transactions with no Customer ID
    first_purchase_date   DATE NULL,
    last_purchase_date    DATE NULL,
    lifetime_orders       INT  NOT NULL,
    lifetime_net_revenue  DECIMAL(14,2) NULL,
    primary_country       VARCHAR(60) NULL,
    cohort_month          DATE NULL,
    recency_days          INT  NULL,
    customer_segment      VARCHAR(30) NOT NULL,
    is_identified         BOOLEAN     NOT NULL
);

-- ---------------------------------------------------------------- fact (grain: one invoice line)
CREATE TABLE fact_sales (
    sales_line_id           INT PRIMARY KEY,
    invoice_no              VARCHAR(12)  NOT NULL,
    invoice_datetime        DATETIME     NOT NULL,
    invoice_date            DATE         NOT NULL,
    stock_code              VARCHAR(20)  NOT NULL,
    customer_id             VARCHAR(10)  NOT NULL,
    is_identified_customer  BOOLEAN      NOT NULL,
    country                 VARCHAR(60)  NOT NULL,
    txn_type                VARCHAR(10)  NOT NULL,   -- Sale / Return
    line_category           VARCHAR(30)  NOT NULL,
    quantity                INT          NOT NULL,   -- negative on returns
    unit_price              DECIMAL(12,3) NOT NULL,
    line_value              DECIMAL(14,2) NOT NULL,  -- quantity x unit_price, negative on returns
    source_sheet            VARCHAR(20)  NOT NULL,
    KEY ix_date (invoice_date),
    KEY ix_customer (customer_id),
    KEY ix_product (stock_code),
    KEY ix_country (country),
    CONSTRAINT fk_prod FOREIGN KEY (stock_code)  REFERENCES dim_product(stock_code),
    CONSTRAINT fk_cust FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id),
    CONSTRAINT fk_ctry FOREIGN KEY (country)     REFERENCES dim_country(country)
);

-- ---------------------------------------------------------------- load
LOAD DATA LOCAL INFILE 'data/processed/dim_product.csv' INTO TABLE dim_product
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' IGNORE 1 LINES
(stock_code, line_category, product_description, product_group, @f, @l, abc_class)
SET first_sold_date = NULLIF(@f, ''), last_sold_date = NULLIF(@l, '');

LOAD DATA LOCAL INFILE 'data/processed/dim_country.csv' INTO TABLE dim_country
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' IGNORE 1 LINES
(country, country_name, region, @d)
SET is_domestic = (@d = 'True');

LOAD DATA LOCAL INFILE 'data/processed/dim_customer.csv' INTO TABLE dim_customer
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' IGNORE 1 LINES
(customer_id, @fp, @lp, lifetime_orders, @rev, @pc, @cm, @rd, customer_segment, @idf)
SET first_purchase_date  = NULLIF(@fp, ''),
    last_purchase_date   = NULLIF(@lp, ''),
    lifetime_net_revenue = NULLIF(@rev, ''),
    primary_country      = NULLIF(@pc, ''),
    cohort_month         = NULLIF(@cm, ''),
    recency_days         = NULLIF(@rd, '') + 0,
    is_identified        = (@idf = 'True');

LOAD DATA LOCAL INFILE 'data/processed/fact_sales.csv' INTO TABLE fact_sales
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' IGNORE 1 LINES
(sales_line_id, invoice_no, invoice_datetime, invoice_date, stock_code, customer_id, @idc,
 country, txn_type, line_category, quantity, unit_price, line_value, source_sheet)
SET is_identified_customer = (@idc = 'True');

-- ---------------------------------------------------------------- calendar
-- Fiscal year runs December to November, so that FY2010 and FY2011 are complete
-- 12-month periods (the data starts 1 Dec 2009 and ends 9 Dec 2011).
SET SESSION cte_max_recursion_depth = 2000;
CREATE TABLE dim_date AS
WITH RECURSIVE d AS (
    SELECT DATE('2009-12-01') AS dt
    UNION ALL SELECT dt + INTERVAL 1 DAY FROM d WHERE dt < '2011-12-31'
)
SELECT dt                                              AS date_key,
       YEAR(dt)                                        AS calendar_year,
       MONTH(dt)                                       AS month_no,
       DATE_FORMAT(dt, '%b')                           AS month_name,
       DATE_FORMAT(dt, '%Y-%m-01')                     AS month_start,
       YEAR(dt) + (MONTH(dt) = 12)                     AS fiscal_year,      -- Dec belongs to next FY
       MOD(MONTH(dt), 12) + 1                          AS fiscal_month_no,  -- Dec = 1 ... Nov = 12
       QUARTER(dt)                                     AS calendar_quarter,
       DAYOFWEEK(dt)                                   AS weekday_no,
       DATE_FORMAT(dt, '%a')                           AS weekday_name
FROM d;
ALTER TABLE dim_date ADD PRIMARY KEY (date_key);

-- ---------------------------------------------------------------- load checks
SELECT 'fact_sales' AS tbl, COUNT(*) AS row_count, ROUND(SUM(line_value), 2) AS total_value FROM fact_sales
UNION ALL SELECT 'dim_product', COUNT(*), NULL FROM dim_product
UNION ALL SELECT 'dim_customer', COUNT(*), NULL FROM dim_customer
UNION ALL SELECT 'dim_country', COUNT(*), NULL FROM dim_country
UNION ALL SELECT 'dim_date', COUNT(*), NULL FROM dim_date;
