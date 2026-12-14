"""
Generates the Power BI Project (PBIP) for the Commercial Performance Intelligence Dashboard:
  powerbi/commercial_dashboard.pbip
  powerbi/commercial_dashboard.SemanticModel/   (TMDL: tables, relationships, DAX measures)
  powerbi/commercial_dashboard.Report/          (PBIR: 4 pages of visuals)

Run from the project root:  python powerbi/build_pbip.py
Re-running overwrites the generated folders, so make manual edits in Power BI Desktop
(and commit them) only after you stop using this script.
"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "commercial_dashboard"
SM = HERE / f"{NAME}.SemanticModel"
RP = HERE / f"{NAME}.Report"
NS = uuid.UUID("7d0f4f0e-2c55-4c43-9a51-0d6b1c2f9a11")


def tag(*parts) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def hexid(*parts) -> str:
    return uuid.uuid5(NS, "/".join(parts)).hex[:20]


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def wjson(path: Path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


# =============================================================================
# 1. SEMANTIC MODEL (TMDL)
# =============================================================================
def q(name: str) -> str:
    """Quote a TMDL object name when needed."""
    return f"'{name}'" if any(c in name for c in " .=:'%#()/&-") else name


def column(table, name, dtype, src=None, hidden=False, fmt=None, sort_by=None, key=False, category=None):
    lines = [f"\tcolumn {q(name)}",
             f"\t\tdataType: {dtype}"]
    if key:
        lines.append("\t\tisKey")
    if hidden:
        lines.append("\t\tisHidden")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if category:
        lines.append(f"\t\tdataCategory: {category}")
    lines += [f"\t\tlineageTag: {tag(table, 'col', name)}",
              "\t\tsummarizeBy: none",
              f"\t\tsourceColumn: {src or name}"]
    if sort_by:
        lines.append(f"\t\tsortByColumn: {q(sort_by)}")
    lines += ["", "\t\tannotation SummarizationSetBy = Automatic", ""]
    return "\n".join(lines)


def measure(table, name, dax, fmt, folder, desc):
    body = dax.strip("\n")
    out = [f"\t/// {desc}"]
    if "\n" in body:
        out.append(f"\tmeasure {q(name)} =")
        out += ["\t\t\t" + ln for ln in body.splitlines()]
    else:
        out.append(f"\tmeasure {q(name)} = {body}")
    out += [f"\t\tformatString: {fmt}",
            f"\t\tdisplayFolder: {folder}",
            f"\t\tlineageTag: {tag(table, 'measure', name)}", ""]
    return "\n".join(out)


def m_partition(table, m_code):
    lines = [f"\tpartition {q(table)} = m", "\t\tmode: import", "\t\tsource ="]
    lines += ["\t\t\t\t" + ln for ln in m_code.strip("\n").splitlines()]
    return "\n".join(lines) + "\n"


def table_tmdl(name, cols, partition, measures=(), desc=None, data_category=None):
    head = []
    if desc:
        head.append(f"/// {desc}")
    head.append(f"table {q(name)}")
    if data_category:
        head.append(f"\tdataCategory: {data_category}")
    head += [f"\tlineageTag: {tag(name)}", ""]
    return "\n".join(head) + "\n" + "\n".join(measures) + "\n" + "\n".join(cols) + "\n" + partition + \
        "\n\tannotation PBI_ResultType = Table\n"


CSV = lambda file: f'Csv.Document(File.Contents(DataFolder & "{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])'
BLANK_TO_NULL = 'Table.TransformColumns(Promoted, {}, each if _ = "" then null else _)'

FMT_GBP = '"£"#,0'
FMT_GBP2 = '"£"#,0.00'
FMT_INT = "#,0"
FMT_PCT = "0.0%"
FMT_DEC = "#,0.00"

# --- shared filter fragments used in every measure (documented in docs/04_data_model_and_dax.md)
PRODUCT = "Sales[line_category] = \"Product\""
SALE = "Sales[txn_type] = \"Sale\""
RET = "Sales[txn_type] = \"Return\""
IDENT = "Sales[is_identified_customer] = TRUE ()"

MEASURES = [
    # name, DAX, format, folder, description
    ("Gross Sales", f"CALCULATE ( SUM ( Sales[line_value] ), {PRODUCT}, {SALE} )", FMT_GBP, "1 Revenue",
     "Value of product sale lines before returns. Excludes postage, discounts and manual adjustments."),
    ("Returns Value", f"-CALCULATE ( SUM ( Sales[line_value] ), {PRODUCT}, {RET} )", FMT_GBP, "1 Revenue",
     "Value of product cancellations/returns, shown as a positive number. Booked in the month of the cancellation."),
    ("Net Revenue", "[Gross Sales] - [Returns Value]", FMT_GBP, "1 Revenue",
     "Headline revenue: product sales minus product returns. Revenue, not profit: the data has no costs."),
    ("Return Rate %", "DIVIDE ( [Returns Value], [Gross Sales] )", FMT_PCT, "1 Revenue",
     "Returns value as a share of gross sales."),
    ("Other Invoiced Lines", f"CALCULATE ( SUM ( Sales[line_value] ), Sales[line_category] <> \"Product\" )", FMT_GBP, "1 Revenue",
     "Postage & carriage, discounts and manual adjustments. Reported for reconciliation, excluded from product KPIs."),
    ("Total Invoiced (Reconciliation)", "[Net Revenue] + [Other Invoiced Lines]", FMT_GBP, "1 Revenue",
     "Net revenue plus other invoiced lines. Ties back to the clean fact table total."),

    ("Units Sold (Net)", f"CALCULATE ( SUM ( Sales[quantity] ), {PRODUCT} )", FMT_INT, "2 Volume",
     "Units sold minus units returned."),
    ("Gross Units", f"CALCULATE ( SUM ( Sales[quantity] ), {PRODUCT}, {SALE} )", FMT_INT, "2 Volume",
     "Units on product sale lines."),
    ("Orders", f"CALCULATE ( DISTINCTCOUNT ( Sales[invoice_no] ), {PRODUCT}, {SALE} )", FMT_INT, "2 Volume",
     "Distinct sales invoices containing at least one product line. Cancellation invoices are not orders."),
    ("Average Order Value", "DIVIDE ( [Gross Sales], [Orders] )", FMT_GBP2, "2 Volume",
     "Gross sales per order. Gross is used because returns are not linked to the order they reverse."),
    ("Average Selling Price", "DIVIDE ( [Gross Sales], [Gross Units] )", FMT_GBP2, "2 Volume",
     "Gross sales per unit. Moves with both price and product mix."),
    ("Active SKUs", f"CALCULATE ( DISTINCTCOUNT ( Sales[stock_code] ), {PRODUCT}, {SALE} )", FMT_INT, "2 Volume",
     "Distinct products with at least one sale."),

    ("Active Customers", f"CALCULATE ( DISTINCTCOUNT ( Sales[customer_id] ), {PRODUCT}, {SALE}, {IDENT} )", FMT_INT, "3 Customer",
     "Identified customers with at least one product sale. Lines with no Customer ID are never counted as customers."),
    ("Identified Net Revenue", f"CALCULATE ( [Net Revenue], {IDENT} )", FMT_GBP, "3 Customer",
     "Net revenue that can be attributed to an identified customer."),
    ("Revenue per Customer", "DIVIDE ( [Identified Net Revenue], [Active Customers] )", FMT_GBP, "3 Customer",
     "Identified net revenue per active customer. Numerator and denominator both exclude unidentified lines."),
    ("Orders per Customer", f"DIVIDE ( CALCULATE ( [Orders], {IDENT} ), [Active Customers] )", FMT_DEC, "3 Customer",
     "Average number of orders per active identified customer."),
    ("Unidentified Revenue %", "DIVIDE ( [Net Revenue] - [Identified Net Revenue], [Net Revenue] )", FMT_PCT, "3 Customer",
     "Share of net revenue with no Customer ID. A coverage KPI: customer insights describe only the rest."),
    ("Repeat Customers", f"""
VAR CustomerOrders =
    CALCULATETABLE (
        ADDCOLUMNS (
            VALUES ( Sales[customer_id] ),
            "@Orders", CALCULATE ( DISTINCTCOUNT ( Sales[invoice_no] ) )
        ),
        {PRODUCT},
        {SALE},
        {IDENT}
    )
RETURN
    COUNTROWS ( FILTER ( CustomerOrders, [@Orders] >= 2 ) )""", FMT_INT, "3 Customer",
     "Active customers with two or more orders in the selected period."),
    ("Repeat Customer Rate %", "DIVIDE ( [Repeat Customers], [Active Customers] )", FMT_PCT, "3 Customer",
     "Share of active customers who ordered at least twice in the selected period."),
    ("New Customers", f"""
VAR PeriodStart = MIN ( 'Calendar'[Date] )
VAR PeriodEnd = MAX ( 'Calendar'[Date] )
VAR ActiveIds =
    CALCULATETABLE ( VALUES ( Sales[customer_id] ), {PRODUCT}, {SALE}, {IDENT} )
RETURN
    COUNTROWS (
        FILTER (
            ActiveIds,
            VAR FirstPurchase =
                LOOKUPVALUE ( Customer[first_purchase_date], Customer[customer_id], Sales[customer_id] )
            RETURN FirstPurchase >= PeriodStart && FirstPurchase <= PeriodEnd
        )
    ) + 0""", FMT_INT, "3 Customer",
     "Active customers whose first purchase in the data falls in the selected period. Dec 2009 includes existing customers seen for the first time."),
    ("Returning Customers", "[Active Customers] - [New Customers]", FMT_INT, "3 Customer",
     "Active customers who had bought before the selected period."),
    ("Top 10 Customer Share %", """
VAR Top10 =
    TOPN ( 10, VALUES ( Customer[customer_id] ), [Identified Net Revenue], DESC )
RETURN
    DIVIDE ( SUMX ( Top10, [Identified Net Revenue] ), [Identified Net Revenue] )""", FMT_PCT, "3 Customer",
     "Share of identified net revenue from the 10 largest accounts in the current selection. Key-account risk."),
    ("Customer Count (Segment)", "CALCULATE ( COUNTROWS ( Customer ), Customer[is_identified] = TRUE () )", FMT_INT, "3 Customer",
     "Number of identified customers in each segment (segments are as of 9 Dec 2011, not filtered by date)."),

    ("Net Revenue LY", """
VAR LastDataDate = CALCULATE ( MAX ( Sales[invoice_date] ), REMOVEFILTERS () )
VAR DatesWithData = FILTER ( VALUES ( 'Calendar'[Date] ), 'Calendar'[Date] <= LastDataDate )
RETURN
    CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( DatesWithData ) )""", FMT_GBP, "4 Time Intelligence",
     "Net revenue for the same dates one year earlier, limited to dates that have data (like-for-like December)."),
    ("Net Revenue YoY %", "IF ( NOT ISBLANK ( [Net Revenue LY] ), DIVIDE ( [Net Revenue] - [Net Revenue LY], [Net Revenue LY] ) )", FMT_PCT, "4 Time Intelligence",
     "Year-over-year growth in net revenue, like-for-like."),
    ("Net Revenue YoY Change", "IF ( NOT ISBLANK ( [Net Revenue LY] ), [Net Revenue] - [Net Revenue LY] )", FMT_GBP, "4 Time Intelligence",
     "Absolute change in net revenue versus last year."),
    ("Net Revenue PM", "CALCULATE ( [Net Revenue], DATEADD ( 'Calendar'[Date], -1, MONTH ) )", FMT_GBP, "4 Time Intelligence",
     "Net revenue in the previous month."),
    ("Net Revenue MoM %", "DIVIDE ( [Net Revenue] - [Net Revenue PM], [Net Revenue PM] )", FMT_PCT, "4 Time Intelligence",
     "Month-on-month growth. Noisy because of seasonality; read YoY first."),
    ("Active Customers LY", "CALCULATE ( [Active Customers], SAMEPERIODLASTYEAR ( 'Calendar'[Date] ) )", FMT_INT, "4 Time Intelligence",
     "Active customers in the same period last year."),
    ("Active Customers YoY %", "IF ( NOT ISBLANK ( [Active Customers LY] ), DIVIDE ( [Active Customers] - [Active Customers LY], [Active Customers LY] ) )", FMT_PCT, "4 Time Intelligence",
     "Growth in active customers versus last year."),
    ("Average Order Value LY", "CALCULATE ( [Average Order Value], SAMEPERIODLASTYEAR ( 'Calendar'[Date] ) )", FMT_GBP2, "4 Time Intelligence",
     "Average order value in the same period last year."),
    ("Average Order Value YoY %", "IF ( NOT ISBLANK ( [Average Order Value LY] ), DIVIDE ( [Average Order Value] - [Average Order Value LY], [Average Order Value LY] ) )", FMT_PCT, "4 Time Intelligence",
     "Change in average order value versus last year."),
    ("Gross Units YoY %", "VAR LY = CALCULATE ( [Gross Units], SAMEPERIODLASTYEAR ( 'Calendar'[Date] ) ) RETURN IF ( NOT ISBLANK ( LY ), DIVIDE ( [Gross Units] - LY, LY ) )", FMT_PCT, "4 Time Intelligence",
     "Change in units sold versus last year."),
    ("Average Selling Price YoY %", "VAR LY = CALCULATE ( [Average Selling Price], SAMEPERIODLASTYEAR ( 'Calendar'[Date] ) ) RETURN IF ( NOT ISBLANK ( LY ), DIVIDE ( [Average Selling Price] - LY, LY ) )", FMT_PCT, "4 Time Intelligence",
     "Change in average selling price versus last year (price and mix)."),

    ("Product Contribution %", "DIVIDE ( [Net Revenue], CALCULATE ( [Net Revenue], ALLSELECTED ( Product ) ) )", FMT_PCT, "5 Contribution",
     "Product's share of net revenue within the current selection."),
    ("Country Contribution %", "DIVIDE ( [Net Revenue], CALCULATE ( [Net Revenue], ALLSELECTED ( Country ) ) )", FMT_PCT, "5 Contribution",
     "Country's share of OUR net revenue within the current selection. Not market share."),
    ("International Revenue %", "DIVIDE ( CALCULATE ( [Net Revenue], Country[is_domestic] = FALSE () ), CALCULATE ( [Net Revenue], REMOVEFILTERS ( Country ) ) )", FMT_PCT, "5 Contribution",
     "Share of net revenue from outside the UK."),
    ("Top 20% SKU Revenue Share %", """
VAR SkuRevenue =
    FILTER (
        ADDCOLUMNS ( VALUES ( Product[stock_code] ), "@Rev", [Net Revenue] ),
        [@Rev] > 0
    )
VAR TopCount = INT ( COUNTROWS ( SkuRevenue ) * 0.2 )
RETURN
    DIVIDE ( SUMX ( TOPN ( TopCount, SkuRevenue, [@Rev], DESC ), [@Rev] ), [Net Revenue] )""", FMT_PCT, "5 Contribution",
     "Share of net revenue from the top 20% of selling SKUs (Pareto check)."),
    ("Product Rank", "IF ( NOT ISBLANK ( [Net Revenue] ), RANKX ( ALLSELECTED ( Product[stock_code] ), [Net Revenue], , DESC, Dense ) )", "0", "5 Contribution",
     "Rank of a SKU by net revenue within the current selection."),
]


def build_semantic_model():
    if SM.exists():
        shutil.rmtree(SM)
    d = SM / "definition"
    wjson(SM / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": tag("sm-logical")}})
    wjson(SM / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}})
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1601\n\n")
    write(d / "model.tmdl", "\n".join([
        "model Model",
        "\tculture: en-GB",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "\tsourceQueryCulture: en-GB",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        'annotation PBI_QueryOrder = ["DataFolder","Sales","Product","Customer","Country","Calendar"]',
        "",
        "ref table Sales", "ref table Product", "ref table Customer", "ref table Country", "ref table Calendar", ""]))
    write(d / "expressions.tmdl", "\n".join([
        "/// Folder that holds the CSVs exported by src/cleaning.py. Must end with a backslash.",
        'expression DataFolder = "C:\\\\commercial-performance-intelligence\\\\data\\\\processed\\\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag('param', 'DataFolder')}",
        "",
        "\tannotation PBI_ResultType = Text", ""]))

    # ---- Sales (fact)
    sales_cols = [
        column("Sales", "sales_line_id", "int64", hidden=True, fmt="0"),
        column("Sales", "invoice_no", "string"),
        column("Sales", "invoice_date", "dateTime", hidden=True, fmt="dd mmm yyyy"),
        column("Sales", "stock_code", "string", hidden=True),
        column("Sales", "customer_id", "string", hidden=True),
        column("Sales", "is_identified_customer", "boolean"),
        column("Sales", "country", "string", hidden=True),
        column("Sales", "txn_type", "string"),
        column("Sales", "line_category", "string"),
        column("Sales", "quantity", "int64", fmt="#,0"),
        column("Sales", "unit_price", "double", fmt=FMT_GBP2),
        column("Sales", "line_value", "decimal", fmt=FMT_GBP2),
    ]
    sales_m = f"""
let
    Source = {CSV("fact_sales.csv")},
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Removed = Table.RemoveColumns(Promoted, {{"invoice_datetime", "source_sheet"}}),
    Typed = Table.TransformColumnTypes(Removed, {{
        {{"sales_line_id", Int64.Type}}, {{"invoice_no", type text}}, {{"invoice_date", type date}},
        {{"stock_code", type text}}, {{"customer_id", type text}}, {{"is_identified_customer", type logical}},
        {{"country", type text}}, {{"txn_type", type text}}, {{"line_category", type text}},
        {{"quantity", Int64.Type}}, {{"unit_price", type number}}, {{"line_value", Currency.Type}}}}, "en-US")
in
    Typed"""
    ms = [measure("Sales", *m) for m in MEASURES]
    write(d / "tables" / "Sales.tmdl", table_tmdl("Sales", sales_cols, m_partition("Sales", sales_m), ms,
                                                 desc="Fact table. Grain: one invoice line (sale or return). Source: data/processed/fact_sales.csv"))

    # ---- Product
    prod_cols = [
        column("Product", "stock_code", "string", key=True),
        column("Product", "product_description", "string"),
        column("Product", "product_group", "string"),
        column("Product", "line_category", "string"),
        column("Product", "abc_class", "string"),
        column("Product", "first_sold_date", "dateTime", fmt="dd mmm yyyy"),
        column("Product", "last_sold_date", "dateTime", fmt="dd mmm yyyy"),
    ]
    prod_m = f"""
let
    Source = {CSV("dim_product.csv")},
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Nulls = {BLANK_TO_NULL},
    Typed = Table.TransformColumnTypes(Nulls, {{
        {{"stock_code", type text}}, {{"line_category", type text}}, {{"product_description", type text}},
        {{"product_group", type text}}, {{"first_sold_date", type date}}, {{"last_sold_date", type date}},
        {{"abc_class", type text}}}}, "en-US")
in
    Typed"""
    write(d / "tables" / "Product.tmdl", table_tmdl("Product", prod_cols, m_partition("Product", prod_m),
                                                   desc="Product dimension. product_group is keyword-based and approximate; abc_class is on full-period revenue."))

    # ---- Customer
    cust_cols = [
        column("Customer", "customer_id", "string", key=True),
        column("Customer", "customer_segment", "string"),
        column("Customer", "primary_country", "string"),
        column("Customer", "first_purchase_date", "dateTime", fmt="dd mmm yyyy"),
        column("Customer", "last_purchase_date", "dateTime", fmt="dd mmm yyyy"),
        column("Customer", "cohort_month", "dateTime", fmt="mmm yyyy"),
        column("Customer", "lifetime_orders", "int64", fmt="#,0"),
        column("Customer", "lifetime_net_revenue", "decimal", fmt=FMT_GBP),
        column("Customer", "recency_days", "int64", fmt="#,0"),
        column("Customer", "is_identified", "boolean"),
    ]
    cust_m = f"""
let
    Source = {CSV("dim_customer.csv")},
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Nulls = {BLANK_TO_NULL},
    Typed = Table.TransformColumnTypes(Nulls, {{
        {{"customer_id", type text}}, {{"first_purchase_date", type date}}, {{"last_purchase_date", type date}},
        {{"lifetime_orders", Int64.Type}}, {{"lifetime_net_revenue", Currency.Type}}, {{"primary_country", type text}},
        {{"cohort_month", type date}}, {{"recency_days", type number}}, {{"customer_segment", type text}},
        {{"is_identified", type logical}}}}, "en-US"),
    RecencyInt = Table.TransformColumnTypes(Typed, {{{{"recency_days", Int64.Type}}}})
in
    RecencyInt"""
    write(d / "tables" / "Customer.tmdl", table_tmdl("Customer", cust_cols, m_partition("Customer", cust_m),
                                                    desc="Customer dimension. 'Unknown' is the single member for lines with no Customer ID. Segments are as of 9 Dec 2011."))

    # ---- Country
    ctry_cols = [
        column("Country", "country", "string", key=True, hidden=True),
        column("Country", "country_name", "string", category="Country"),
        column("Country", "region", "string"),
        column("Country", "is_domestic", "boolean"),
    ]
    ctry_m = f"""
let
    Source = {CSV("dim_country.csv")},
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{
        {{"country", type text}}, {{"country_name", type text}}, {{"region", type text}}, {{"is_domestic", type logical}}}}, "en-US")
in
    Typed"""
    write(d / "tables" / "Country.tmdl", table_tmdl("Country", ctry_cols, m_partition("Country", ctry_m),
                                                   desc="Market dimension: invoice country, display name and region."))

    # ---- Calendar (Power Query, marked as date table)
    cal_cols = [
        column("Calendar", "Date", "dateTime", key=True, fmt="dd mmm yyyy"),
        column("Calendar", "Year", "int64", fmt="0"),
        column("Calendar", "Month No", "int64", fmt="0", hidden=True),
        column("Calendar", "Month", "string", sort_by="Fiscal Month No"),
        column("Calendar", "Month Start", "dateTime", fmt="mmm yyyy"),
        column("Calendar", "Year Month", "string", sort_by="Year Month Key"),
        column("Calendar", "Year Month Key", "int64", fmt="0", hidden=True),
        column("Calendar", "Fiscal Year", "int64", fmt="0", hidden=True),
        column("Calendar", "Fiscal Year Label", "string", sort_by="Fiscal Year"),
        column("Calendar", "Fiscal Month No", "int64", fmt="0", hidden=True),
        column("Calendar", "Fiscal Quarter", "string"),
        column("Calendar", "Is Full Fiscal Year", "boolean"),
        column("Calendar", "Has Sales Data", "boolean"),
    ]
    cal_m = """
let
    StartDate = #date(2009, 12, 1),
    EndDate = #date(2011, 12, 31),
    LastDataDate = #date(2011, 12, 9),
    Dates = List.Dates(StartDate, Duration.Days(EndDate - StartDate) + 1, #duration(1, 0, 0, 0)),
    Base = Table.FromList(Dates, Splitter.SplitByNothing(), type table [Date = date]),
    AddYear = Table.AddColumn(Base, "Year", each Date.Year([Date]), Int64.Type),
    AddMonthNo = Table.AddColumn(AddYear, "Month No", each Date.Month([Date]), Int64.Type),
    AddMonth = Table.AddColumn(AddMonthNo, "Month", each Date.ToText([Date], "MMM", "en-GB"), type text),
    AddMonthStart = Table.AddColumn(AddMonth, "Month Start", each Date.StartOfMonth([Date]), type date),
    AddYearMonth = Table.AddColumn(AddMonthStart, "Year Month", each Date.ToText([Date], "MMM yyyy", "en-GB"), type text),
    AddYMKey = Table.AddColumn(AddYearMonth, "Year Month Key", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    // Fiscal year runs December to November so that FY2010 and FY2011 are full 12-month years
    AddFY = Table.AddColumn(AddYMKey, "Fiscal Year", each if Date.Month([Date]) = 12 then Date.Year([Date]) + 1 else Date.Year([Date]), Int64.Type),
    AddFYLabel = Table.AddColumn(AddFY, "Fiscal Year Label", each "FY" & Text.From([Fiscal Year]), type text),
    AddFMNo = Table.AddColumn(AddFYLabel, "Fiscal Month No", each Number.Mod(Date.Month([Date]), 12) + 1, Int64.Type),
    AddFQ = Table.AddColumn(AddFMNo, "Fiscal Quarter", each "FQ" & Text.From(Number.RoundUp([Fiscal Month No] / 3)), type text),
    AddFull = Table.AddColumn(AddFQ, "Is Full Fiscal Year", each [Fiscal Year] <= 2011, type logical),
    AddHasData = Table.AddColumn(AddFull, "Has Sales Data", each [Date] <= LastDataDate, type logical)
in
    AddHasData"""
    write(d / "tables" / "Calendar.tmdl", table_tmdl("Calendar", cal_cols, m_partition("Calendar", cal_m),
                                                    desc="Date table (marked as date table). Fiscal year = December to November.",
                                                    data_category="Time"))

    rels = [("Sales", "invoice_date", "Calendar", "Date"), ("Sales", "stock_code", "Product", "stock_code"),
            ("Sales", "customer_id", "Customer", "customer_id"), ("Sales", "country", "Country", "country")]
    write(d / "relationships.tmdl", "\n".join(
        f"relationship {tag('rel', ft, fc)}\n\tfromColumn: {ft}.{q(fc)}\n\ttoColumn: {tt}.{q(tc)}\n"
        for ft, fc, tt, tc in rels))


# =============================================================================
# 2. REPORT (PBIR)
# =============================================================================
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"

C_TEXT, C_SUB, C_BLUE, C_GREY, C_RULE = "#191919", "#666666", "#257de0", "#9aa5b1", "#e6e6e6"


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def mea(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": prop}}


def proj(field):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if kind == "Column":
        p["active"] = True
    return p


def title_obj(text):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'"),
                                      "fontSize": lit("11D"), "fontColor": {"solid": {"color": lit(f"'{C_TEXT}'")}}}}],
            "subTitle": [{"properties": {"show": lit("false")}}]}


class Page:
    def __init__(self, key, display):
        self.key, self.display = key, display
        self.id = hexid("page", key)
        self.visuals = []
        self.z = 0

    def add(self, vtype, x, y, w, h, roles=None, title=None, objects=None, sort=None, name=None):
        self.z += 1000
        vid = hexid("visual", self.key, name or f"{vtype}{self.z}")
        visual = {"visualType": vtype}
        if roles:
            visual["query"] = {"queryState": {r: {"projections": [proj(f) for f in fs]} for r, fs in roles.items()}}
            if sort:
                f, direction = sort
                visual["query"]["sortDefinition"] = {"sort": [{"field": f, "direction": direction}]}
        if objects:
            visual["objects"] = objects
        if title:
            visual["visualContainerObjects"] = title_obj(title)
        visual["drillFilterOtherVisuals"] = True
        self.visuals.append({"$schema": VC, "name": vid,
                             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
                             "visual": visual})

    # ---- convenience builders
    def text(self, x, y, w, h, runs, name):
        paragraphs = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{size}pt", "color": color,
                                                               **({"fontWeight": "bold"} if bold else {})}}]}
                      for t, size, color, bold in runs]
        self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paragraphs}}]}, name=name)

    def header(self, title, question):
        self.text(24, 12, 860, 60, [(title, 18, C_TEXT, True), (question, 10, C_SUB, False)], name="header")

    def card(self, x, y, w, h, measure_name):
        self.add("card", x, y, w, h, roles={"Values": [mea(measure_name)]},
                 objects={"labels": [{"properties": {"fontSize": lit("20D"), "color": {"solid": {"color": lit(f"'{C_TEXT}'")}}}}],
                          "categoryLabels": [{"properties": {"show": lit("true"), "fontSize": lit("9D"),
                                                             "color": {"solid": {"color": lit(f"'{C_SUB}'")}}}}]},
                 name=f"card-{measure_name}")

    def slicer(self, x, y, w, h, field, default=None, name=None):
        objects = {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                   "header": [{"properties": {"fontSize": lit("9D")}}]}
        if default is not None:
            ent, prop = field["Column"]["Expression"]["SourceRef"]["Entity"], field["Column"]["Property"]
            objects["general"] = [{"properties": {"filter": {"filter": {
                "Version": 2,
                "From": [{"Name": "c", "Entity": ent, "Type": 0}],
                "Where": [{"Condition": {"In": {
                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": prop}}],
                    "Values": [[{"Literal": {"Value": default}}]]}}}]}}}}]
            objects["selection"] = [{"properties": {"singleSelect": lit("true")}}]
        self.add("slicer", x, y, w, h, roles={"Values": [field]}, objects=objects, name=name)


def fy_slicer(p, x=1000):
    p.slicer(x, 16, 128, 56, col("Calendar", "Fiscal Year Label"), default="'FY2011'", name="slicer-fy")


def build_pages():
    pages = []

    # ---------------------------------------------------------------- 1. Executive overview
    p = Page("exec", "Executive Commercial Overview")
    p.header("Executive Commercial Overview",
             "Are we growing, what is driving it, and where are we exposed?  |  Net Revenue = product sales minus returns (GBP). Revenue, not profit.")
    fy_slicer(p, 1000)
    p.slicer(1136, 16, 128, 56, col("Country", "region"), name="slicer-region")
    cards = ["Net Revenue", "Net Revenue YoY %", "Active Customers", "Average Order Value", "Return Rate %", "Unidentified Revenue %"]
    for i, m in enumerate(cards):
        p.card(24 + i * 206, 84, 196, 92, m)
    p.add("lineChart", 24, 188, 800, 260,
          roles={"Category": [col("Calendar", "Month")], "Y": [mea("Net Revenue"), mea("Net Revenue LY")]},
          title="Net revenue by fiscal month: selected year vs last year",
          objects={"dataPoint": [{"properties": {"fill": {"solid": {"color": lit(f"'{C_BLUE}'")}}},
                                  "selector": {"metadata": "Sales.Net Revenue"}},
                                 {"properties": {"fill": {"solid": {"color": lit(f"'{C_GREY}'")}}},
                                  "selector": {"metadata": "Sales.Net Revenue LY"}}]},
          name="trend")
    p.add("tableEx", 836, 188, 420, 260,
          roles={"Values": [col("Calendar", "Fiscal Year Label"), mea("Active Customers"), mea("Orders per Customer"),
                            mea("Average Order Value"), mea("Average Selling Price"), mea("Net Revenue")]},
          title="Growth driver tree: customers x frequency x order value", name="drivers")
    p.add("clusteredBarChart", 24, 460, 400, 240,
          roles={"Category": [col("Country", "region")], "Y": [mea("Net Revenue")]},
          title="Net revenue by region", sort=(mea("Net Revenue"), "Descending"), name="region")
    p.add("clusteredBarChart", 436, 460, 400, 240,
          roles={"Category": [col("Product", "product_group")], "Y": [mea("Net Revenue")]},
          title="Net revenue by product group (keyword-based)", sort=(mea("Net Revenue"), "Descending"), name="group")
    p.add("tableEx", 848, 460, 408, 240,
          roles={"Values": [mea("Gross Sales"), mea("Returns Value"), mea("Net Revenue"), mea("Other Invoiced Lines"),
                            mea("Total Invoiced (Reconciliation)")]},
          title="Revenue reconciliation (Finance view)", name="recon")
    pages.append(p)

    # ---------------------------------------------------------------- 2. Product performance
    p = Page("product", "Product Performance")
    p.header("Product Performance",
             "Which products carry the business, which are growing or declining, and how concentrated is the range?")
    fy_slicer(p, 864)
    p.slicer(1000, 16, 128, 56, col("Product", "product_group"), name="slicer-group")
    p.slicer(1136, 16, 128, 56, col("Product", "abc_class"), name="slicer-abc")
    for i, m in enumerate(["Net Revenue", "Active SKUs", "Top 20% SKU Revenue Share %", "Average Selling Price", "Return Rate %"]):
        p.card(24 + i * 248, 84, 236, 92, m)
    p.add("tableEx", 24, 188, 760, 512,
          roles={"Values": [col("Product", "stock_code"), col("Product", "product_description"), col("Product", "product_group"),
                            mea("Net Revenue"), mea("Net Revenue YoY %"), mea("Product Contribution %"),
                            mea("Units Sold (Net)"), mea("Return Rate %")]},
          title="SKU ranking by net revenue", sort=(mea("Net Revenue"), "Descending"), name="sku-table")
    p.add("clusteredBarChart", 796, 188, 460, 250,
          roles={"Category": [col("Product", "product_group")], "Y": [mea("Net Revenue YoY Change")]},
          title="Change in net revenue vs last year, by product group", sort=(mea("Net Revenue YoY Change"), "Descending"),
          name="group-change")
    p.add("clusteredColumnChart", 796, 450, 460, 250,
          roles={"Category": [col("Product", "abc_class")], "Y": [mea("Net Revenue")]},
          title="Net revenue by ABC class (A = top 80% of revenue)", name="abc")
    pages.append(p)

    # ---------------------------------------------------------------- 3. Market performance
    p = Page("market", "Market Performance")
    p.header("Market Performance",
             "How dependent are we on the UK, which markets grow or decline, and where is room to expand?")
    fy_slicer(p, 1000)
    p.slicer(1136, 16, 128, 56, col("Country", "region"), name="slicer-region")
    for i, m in enumerate(["Net Revenue", "International Revenue %", "Net Revenue YoY %", "Active Customers", "Revenue per Customer"]):
        p.card(24 + i * 248, 84, 236, 92, m)
    p.add("tableEx", 24, 188, 700, 512,
          roles={"Values": [col("Country", "country_name"), col("Country", "region"), mea("Net Revenue"), mea("Net Revenue LY"),
                            mea("Net Revenue YoY %"), mea("Country Contribution %"), mea("Active Customers"), mea("Revenue per Customer")]},
          title="Market scorecard", sort=(mea("Net Revenue"), "Descending"), name="market-table")
    p.add("clusteredBarChart", 736, 188, 520, 250,
          roles={"Category": [col("Country", "country_name")], "Y": [mea("Net Revenue YoY Change")]},
          title="Change in net revenue vs last year, by country", sort=(mea("Net Revenue YoY Change"), "Descending"),
          name="country-change")
    p.add("scatterChart", 736, 450, 520, 250,
          roles={"Category": [col("Country", "country_name")], "X": [mea("Active Customers")], "Y": [mea("Revenue per Customer")]},
          title="Accounts vs revenue per account (few accounts + high value = concentration risk)", name="scatter")
    pages.append(p)

    # ---------------------------------------------------------------- 4. Customer insights
    p = Page("customer", "Customer Insights")
    p.header("Customer Insights",
             "Are we keeping our accounts, how often do they buy, and how concentrated is revenue?  |  Identified customers only.")
    fy_slicer(p, 1000)
    p.slicer(1136, 16, 128, 56, col("Country", "region"), name="slicer-region")
    for i, m in enumerate(["Active Customers", "New Customers", "Repeat Customer Rate %", "Revenue per Customer",
                           "Top 10 Customer Share %", "Unidentified Revenue %"]):
        p.card(24 + i * 206, 84, 196, 92, m)
    p.add("lineChart", 24, 188, 620, 250,
          roles={"Category": [col("Calendar", "Year Month")], "Y": [mea("Returning Customers"), mea("New Customers")]},
          title="Active customers per month: returning vs new", name="cust-trend")
    p.add("clusteredBarChart", 656, 188, 600, 250,
          roles={"Category": [col("Customer", "customer_segment")], "Y": [mea("Customer Count (Segment)")]},
          title="Customers by segment (status as of 9 Dec 2011)", sort=(mea("Customer Count (Segment)"), "Descending"),
          name="segments")
    p.add("tableEx", 24, 450, 1232, 250,
          roles={"Values": [col("Customer", "customer_id"), col("Customer", "primary_country"), col("Customer", "customer_segment"),
                            mea("Identified Net Revenue"), mea("Net Revenue YoY %"), mea("Orders"), mea("Average Order Value"),
                            col("Customer", "last_purchase_date")]},
          title="Account scorecard (input for account reviews)", sort=(mea("Identified Net Revenue"), "Descending"),
          name="accounts")
    pages.append(p)
    return pages


def build_report():
    if RP.exists():
        shutil.rmtree(RP)
    wjson(RP / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": tag("report-logical")}})
    wjson(RP / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    # Themes: Microsoft base theme + project theme
    for src, sub in [("CY24SU10.json", "SharedResources/BaseThemes"), ("commercial_theme.json", "RegisteredResources")]:
        target = RP / "StaticResources" / sub
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy(HERE / "theme" / src, target / src)

    dd = RP / "definition"
    wjson(dd / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    wjson(dd / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": {"visual": "1.8.50", "report": "2.0.50", "page": "1.3.50"},
                          "type": "SharedResources"},
            "customTheme": {"name": "commercial_theme.json", "reportVersionAtImport": {"visual": "1.8.50", "report": "2.0.50", "page": "1.3.50"},
                            "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "commercial_theme.json", "path": "commercial_theme.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
    pages = build_pages()
    wjson(dd / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.id for p in pages], "activePageName": pages[0].id})
    for p in pages:
        wjson(dd / "pages" / p.id / "page.json", {
            "$schema": PAGE, "name": p.id, "displayName": p.display, "displayOption": "FitToPage",
            "height": 720, "width": 1280,
            "objects": {"background": [{"properties": {"color": {"solid": {"color": lit("'#F7F8FA'")}},
                                                       "transparency": lit("0D")}}]}})
        for v in p.visuals:
            wjson(dd / "pages" / p.id / "visuals" / v["name"] / "visual.json", v)
    return pages


def build_pbip():
    wjson(HERE / f"{NAME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})


if __name__ == "__main__":
    build_semantic_model()
    pages = build_report()
    build_pbip()
    print(f"Built {NAME}: {len(MEASURES)} measures, {len(pages)} pages, "
          f"{sum(len(p.visuals) for p in pages)} visuals")
