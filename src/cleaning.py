"""
Reproducible cleaning pipeline for the Commercial Performance Intelligence project.

Source: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository.
        https://doi.org/10.24432/C5CG6D (CC BY 4.0)

Run from the project root:
    python src/cleaning.py

Principles
- The raw Excel file is read, never written.
- Nothing disappears silently: every excluded row goes to excluded_lines.csv with a reason,
  and the data-quality report reconciles raw totals to clean totals.
- Revenue only. The data has no cost of goods, so nothing here is profit or margin.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "online_retail_II.xlsx"
CACHE_PATH = ROOT / "data" / "interim" / "raw_combined.parquet"
OUT_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports"

KEY_COLS = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
            "Price", "Customer ID", "Country"]

# ---------------------------------------------------------------------------
# Master-data rules (documented in reports/data_quality_report.md)
# ---------------------------------------------------------------------------
# Non-product StockCodes, grouped by what they are commercially.
CODE_CATEGORY = {
    # Customer-facing, kept in the fact table but NOT in product Net Revenue
    "POST": "Postage & Carriage", "DOT": "Postage & Carriage",
    "C2": "Postage & Carriage", "C3": "Postage & Carriage",
    "D": "Discount",
    "M": "Manual Adjustment", "ADJUST": "Manual Adjustment", "ADJUST2": "Manual Adjustment",
    # Not customer revenue: excluded from the fact table
    "AMAZONFEE": "EXCLUDE:Marketplace fee", "BANK CHARGES": "EXCLUDE:Bank charges",
    "CRUK": "EXCLUDE:Charity commission", "B": "EXCLUDE:Bad debt adjustment",
    "S": "EXCLUDE:Samples", "TEST001": "EXCLUDE:Test product", "TEST002": "EXCLUDE:Test product",
    "GIFT": "EXCLUDE:Gift voucher",
}
FACT_CATEGORIES = ["Product", "Postage & Carriage", "Discount", "Manual Adjustment"]

COUNTRY_MAP = {  # raw value -> (display name, region)
    "United Kingdom": ("United Kingdom", "UK (Domestic)"),
    "EIRE": ("Ireland", "EU"), "RSA": ("South Africa", "Rest of World"),
    "European Community": ("European Community (unspecified)", "EU"),
    "Unspecified": ("Unspecified", "Unspecified"),
    "Channel Islands": ("Channel Islands", "Europe (non-EU)"),
    "Norway": ("Norway", "Europe (non-EU)"), "Switzerland": ("Switzerland", "Europe (non-EU)"),
    "Iceland": ("Iceland", "Europe (non-EU)"),
}
EU = {"Austria", "Belgium", "Cyprus", "Czech Republic", "Denmark", "Finland", "France", "Germany",
      "Greece", "Italy", "Lithuania", "Malta", "Netherlands", "Poland", "Portugal", "Spain", "Sweden"}

# Keyword product groups. Approximate: descriptions are free text. First match wins.
PRODUCT_GROUPS = [
    ("Christmas & Seasonal", r"CHRISTMAS|XMAS|ADVENT|SANTA|REINDEER|SNOWFLAKE|EASTER|HALLOWEEN|BAUBLE"),
    ("Bags & Storage", r"\bBAG\b|BAGS|LUNCH BOX|STORAGE|BASKET|TIN\b|TINS\b|BOX\b|JAR\b|HOLDALL|CASE\b"),
    ("Candles & Lighting", r"CANDLE|T-LIGHT|TLIGHT|LANTERN|LIGHT|LAMP|NIGHT LIGHT"),
    ("Kitchen & Dining", r"MUG|CUP|PLATE|BOWL|TEA|CAKE|BAKING|KITCHEN|NAPKIN|SPOON|TRAY|CUTLERY|APRON|BOTTLE|JUG|COASTER|EGG"),
    ("Home Decor", r"FRAME|CLOCK|CUSHION|DOORSTOP|HEART|SIGN|MIRROR|HOOK|WALL|DOORMAT|VASE|ORNAMENT|DECORATION|BUNTING|GARLAND|WREATH|CHIME|PLAQUE"),
    ("Stationery & Gift Wrap", r"CARD|WRAP|PAPER|NOTEBOOK|PENCIL|PEN\b|STICKER|RIBBON|TAPE|ENVELOPE|CALENDAR|CHALK|GIFT TAG"),
    ("Toys & Kids", r"TOY|GAME|PUZZLE|DOLL|SPACEBOY|DOLLY|KIDS|CHILDREN|PLAYHOUSE|JIGSAW|CRAYON|SKIPPING|PARTY"),
    ("Garden & Outdoor", r"GARDEN|PICNIC|PARASOL|UMBRELLA|BIRD|WATERING|PLANT|FLOWER POT|HAMMOCK"),
    ("Jewellery & Accessories", r"NECKLACE|BRACELET|EARRING|RING\b|HAIR|PURSE|WALLET|KEY RING|KEYRING|CHARM|BROOCH"),
]


def load_raw(use_cache: bool = True) -> pd.DataFrame:
    """Read all sheets as text-safe types and tag each row with its sheet."""
    if use_cache and CACHE_PATH.exists():
        return pd.read_parquet(CACHE_PATH)
    sheets = pd.read_excel(RAW_PATH, sheet_name=None,
                           dtype={"Invoice": str, "StockCode": str, "Description": str})
    raw = pd.concat([d.assign(source_sheet=n) for n, d in sheets.items()], ignore_index=True)
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw.to_parquet(CACHE_PATH, index=False)
    return raw


def _value(d: pd.DataFrame) -> float:
    return float((d["Quantity"] * d["Price"]).sum())


def clean(raw: pd.DataFrame) -> dict:
    """Apply every rule in order and return clean tables plus an audit log."""
    log = []          # one entry per step, for the reconciliation waterfall
    excluded = []     # rows removed, with the reason

    def step(name, removed: pd.DataFrame, rule: str):
        log.append({"step": name, "rule": rule, "rows_removed": int(len(removed)),
                    "value_removed": round(_value(removed), 2)})
        if len(removed):
            excluded.append(removed.assign(exclusion_reason=name))

    df = raw.copy()
    df["Invoice"] = df["Invoice"].str.strip()
    df["StockCode"] = df["StockCode"].str.strip().str.upper()
    df["Description"] = df["Description"].str.strip()
    log.append({"step": "Raw (both sheets stacked)", "rule": "Read all sheets",
                "rows_removed": 0, "value_removed": 0.0,
                "rows_after": len(df), "value_after": round(_value(df), 2)})

    # 1. Sheet overlap. Sheet 2 repeats 1-9 Dec 2010 from sheet 1. Prove it, then drop sheet 2's copy.
    sheets = sorted(df["source_sheet"].unique())
    s1_end = df.loc[df.source_sheet == sheets[0], "InvoiceDate"].max()
    s2_start = df.loc[df.source_sheet == sheets[1], "InvoiceDate"].min()
    win = lambda s: df[(df.source_sheet == s) & df.InvoiceDate.between(s2_start, s1_end)]
    a, b = win(sheets[0]), win(sheets[1])
    same = (a[KEY_COLS].astype(str).sort_values(KEY_COLS).reset_index(drop=True)
            .equals(b[KEY_COLS].astype(str).sort_values(KEY_COLS).reset_index(drop=True)))
    assert same, "Overlap rows differ between sheets: investigate before dropping"
    step("Sheet overlap (duplicate extract)", b,
         f"Rows in '{sheets[1]}' dated {s2_start:%Y-%m-%d} to {s1_end:%Y-%m-%d} are an exact copy of '{sheets[0]}'")
    df = df.drop(b.index)

    # 2. Exact duplicate lines within an extract (assumed system duplication).
    dup = df.duplicated(subset=KEY_COLS, keep="first")
    step("Exact duplicate line", df[dup], "All 8 fields identical within the same sheet; first kept")
    df = df[~dup]

    # 3. Classify each line.
    is_product = df.StockCode.str.match(r"^\d{5}[A-Z]{0,2}$") | df.StockCode.str.match(r"^(DCGS|SP\d)")
    cat = df.StockCode.map(CODE_CATEGORY)
    cat = cat.where(cat.notna(), np.where(df.StockCode.str.startswith("GIFT_"), "EXCLUDE:Gift voucher",
                                          np.where(is_product, "Product", "EXCLUDE:Unclassified code")))
    df["line_category"] = cat
    df["is_cancellation"] = df.Invoice.str.startswith("C")

    # 4. Non-revenue codes (fees, bad debt, tests, samples, vouchers).
    m = df.line_category.str.startswith("EXCLUDE")
    for reason, part in df[m].groupby("line_category"):
        step(f"Non-revenue code: {reason.split(':', 1)[1]}", part,
             "StockCode is a fee, charge, adjustment, sample, test or voucher, not a sale")
    df = df[~m]

    # 5. Stock write-offs: negative qty on a normal invoice (price 0, no customer).
    m = (~df.is_cancellation) & (df.Quantity < 0)
    step("Stock write-off (not a sale)", df[m], "Negative quantity on a non-C invoice: warehouse adjustment")
    df = df[~m]

    # 6. Zero or negative price on remaining lines.
    m = df.Price <= 0
    step("Zero or negative price", df[m], "No revenue; usually free/system lines")
    df = df[~m]

    # 7. Cancellation lines with positive quantity (data-entry anomaly).
    m = df.is_cancellation & (df.Quantity > 0)
    step("Cancellation with positive quantity", df[m], "Contradictory sign")
    df = df[~m]

    # 8. Order-entry errors: a large sale fully reversed within 24h, same customer and code,
    #    either as an equal-and-opposite product line or as a Manual credit of equal value.
    df["line_value"] = df.Quantity * df.Price
    big = df[(~df.is_cancellation) & (df.line_category == "Product")
             & (df.line_value >= 5000) & df["Customer ID"].notna()]
    canc = df[df.is_cancellation & df["Customer ID"].notna()]
    pairs, used = [], set()
    for idx, r in big.iterrows():
        c = canc[(canc["Customer ID"] == r["Customer ID"])
                 & canc.InvoiceDate.between(r.InvoiceDate, r.InvoiceDate + pd.Timedelta("1D"))
                 & (np.isclose(-canc.line_value, r.line_value))
                 & ((canc.StockCode == r.StockCode) | (canc.StockCode == "M"))
                 & ~canc.index.isin(used)]
        if len(c):
            pairs += [idx, c.index[0]]
            used.add(c.index[0])
    m = df.index.isin(pairs)
    step("Order-entry error reversed within 24h", df[m],
         "Sale >= 5,000 fully reversed (same customer, same value) within 24h; both legs removed")
    df = df[~m]

    # 9. Standardise fields for the model.
    df["txn_type"] = np.where(df.is_cancellation, "Return", "Sale")
    df["customer_id"] = df["Customer ID"].map(lambda x: "Unknown" if pd.isna(x) else str(int(x)))
    df["is_identified_customer"] = df["Customer ID"].notna()
    df["invoice_date"] = df.InvoiceDate.dt.normalize()

    fact = df.rename(columns={"Invoice": "invoice_no", "StockCode": "stock_code",
                              "Quantity": "quantity", "Price": "unit_price",
                              "InvoiceDate": "invoice_datetime", "Country": "country"})[
        ["invoice_no", "invoice_datetime", "invoice_date", "stock_code", "customer_id",
         "is_identified_customer", "country", "txn_type", "line_category",
         "quantity", "unit_price", "line_value", "source_sheet"]].reset_index(drop=True)
    fact.insert(0, "sales_line_id", np.arange(1, len(fact) + 1))
    fact["line_value"] = fact.line_value.round(2)

    log.append({"step": "Clean fact table", "rule": "", "rows_removed": 0, "value_removed": 0.0,
                "rows_after": len(fact), "value_after": round(float(fact.line_value.sum()), 2)})

    return {"fact": fact, "excluded": pd.concat(excluded) if excluded else pd.DataFrame(),
            "log": pd.DataFrame(log), "products_src": df}


def build_dimensions(fact: pd.DataFrame, raw_description: pd.Series) -> dict:
    """raw_description: the original Description of each fact row (same order as fact)."""
    sales = fact[fact.txn_type == "Sale"]
    prod_lines = fact[fact.line_category == "Product"]

    # --- Product: canonical description = most frequent UPPERCASE description on sale lines
    #     (lowercase descriptions are warehouse notes like "damaged").
    src = sales.assign(Description=raw_description.values[sales.index])
    good = src[src.Description.notna() & (src.Description == src.Description.str.upper())]
    desc = good.groupby("stock_code").Description.agg(lambda s: s.value_counts().index[0])
    allcodes = fact[["stock_code", "line_category"]].drop_duplicates("stock_code").set_index("stock_code")
    dim_p = allcodes.join(desc.rename("product_description"))
    dim_p["product_description"] = dim_p.product_description.fillna(dim_p.index.to_series())
    grp = pd.Series("Other", index=dim_p.index)
    for name, pat in reversed(PRODUCT_GROUPS):   # reversed so the first pattern wins
        grp[dim_p.product_description.str.contains(pat, regex=True, na=False)] = name
    dim_p["product_group"] = np.where(dim_p.line_category == "Product", grp, dim_p.line_category)
    first_last = prod_lines[prod_lines.txn_type == "Sale"].groupby("stock_code").invoice_date.agg(["min", "max"])
    dim_p = dim_p.join(first_last.rename(columns={"min": "first_sold_date", "max": "last_sold_date"}))
    # ABC class on full-period net product revenue (A = top 80% of revenue, B = next 15%, C = rest)
    net = prod_lines.groupby("stock_code").line_value.sum().sort_values(ascending=False)
    cum = net.clip(lower=0).cumsum() / net.clip(lower=0).sum()
    abc = pd.Series(np.select([cum <= 0.80, cum <= 0.95], ["A", "B"], "C"), index=net.index)
    dim_p["abc_class"] = abc.reindex(dim_p.index).fillna("n/a")
    dim_p.loc[dim_p.line_category != "Product", "abc_class"] = "n/a"
    dim_p = dim_p.reset_index().rename(columns={"index": "stock_code"})

    # --- Country
    countries = sorted(fact.country.dropna().unique())
    rows = []
    for c in countries:
        name, region = COUNTRY_MAP.get(c, (c, "EU" if c in EU else "Rest of World"))
        rows.append({"country": c, "country_name": name, "region": region,
                     "is_domestic": c == "United Kingdom"})
    dim_c = pd.DataFrame(rows)

    # --- Customer (identified only, plus one Unknown member)
    ident = prod_lines[prod_lines.is_identified_customer]
    s = ident[ident.txn_type == "Sale"]
    primary_country = (s.groupby(["customer_id", "country"]).size().reset_index(name="n")
                       .sort_values(["customer_id", "n"], ascending=[True, False])
                       .drop_duplicates("customer_id").set_index("customer_id").country)
    agg = s.groupby("customer_id").agg(first_purchase_date=("invoice_date", "min"),
                                       last_purchase_date=("invoice_date", "max"),
                                       lifetime_orders=("invoice_no", "nunique"))
    agg["lifetime_net_revenue"] = ident.groupby("customer_id").line_value.sum().round(2)
    agg["primary_country"] = primary_country
    agg["cohort_month"] = agg.first_purchase_date.dt.to_period("M").dt.to_timestamp()
    as_of = fact.invoice_date.max()
    agg["recency_days"] = (as_of - agg.last_purchase_date).dt.days

    def segment(r):
        if r.recency_days > 365:
            return "Lapsed (>12m)"
        if r.recency_days > 180:
            return "At Risk (6-12m)"
        if r.lifetime_orders >= 10:
            return "Loyal (10+ orders)"
        if r.lifetime_orders >= 2:
            return "Repeat (2-9 orders)"
        return "One-time"
    agg["customer_segment"] = agg.apply(segment, axis=1)
    # Customers that only ever returned (no sale in the window) get the remaining info
    only_returns = set(ident.customer_id) - set(agg.index)
    extra = pd.DataFrame(index=sorted(only_returns))
    extra["customer_segment"] = "Returns only"
    extra["lifetime_net_revenue"] = ident[ident.customer_id.isin(only_returns)].groupby("customer_id").line_value.sum().round(2)
    extra["lifetime_orders"] = 0
    extra["primary_country"] = ident[ident.customer_id.isin(only_returns)].groupby("customer_id").country.first()
    dim_cu = pd.concat([agg, extra])
    # Customers who appear only on non-product lines (e.g. postage) still need a dimension row
    others = set(fact.loc[fact.is_identified_customer, "customer_id"]) - set(dim_cu.index)
    if others:
        o = pd.DataFrame(index=sorted(others))
        o["customer_segment"] = "Non-product only"; o["lifetime_orders"] = 0; o["lifetime_net_revenue"] = 0.0
        o["primary_country"] = fact[fact.customer_id.isin(others)].groupby("customer_id").country.first()
        dim_cu = pd.concat([dim_cu, o])
    dim_cu.index.name = "customer_id"
    dim_cu = dim_cu.reset_index()
    dim_cu["is_identified"] = True
    unknown = pd.DataFrame([{"customer_id": "Unknown", "customer_segment": "Unidentified",
                             "is_identified": False, "lifetime_orders": 0}])
    dim_cu = pd.concat([dim_cu, unknown], ignore_index=True)
    dim_cu["lifetime_orders"] = dim_cu.lifetime_orders.astype(int)
    return {"dim_product": dim_p, "dim_country": dim_c, "dim_customer": dim_cu}


def run(use_cache: bool = True) -> dict:
    raw = load_raw(use_cache)
    out = clean(raw)
    fact = out["fact"]
    dims = build_dimensions(fact, out["products_src"]["Description"].reset_index(drop=True))

    # Integrity checks (fail loudly rather than export bad data)
    assert fact.sales_line_id.is_unique
    assert set(fact.stock_code) <= set(dims["dim_product"].stock_code)
    assert set(fact.customer_id) <= set(dims["dim_customer"].customer_id)
    assert set(fact.country) <= set(dims["dim_country"].country)
    assert dims["dim_customer"].customer_id.is_unique and dims["dim_product"].stock_code.is_unique
    assert (fact.loc[fact.txn_type == "Sale", "line_value"] > 0).all()
    assert (fact.loc[fact.txn_type == "Return", "line_value"] < 0).all()
    raw_rows = len(raw); removed = int(out["log"].rows_removed.sum())
    assert raw_rows - removed == len(fact), "Row reconciliation failed"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fact_out = fact.assign(invoice_date=fact.invoice_date.dt.strftime("%Y-%m-%d"),
                           invoice_datetime=fact.invoice_datetime.dt.strftime("%Y-%m-%d %H:%M:%S"))
    fact_out.to_csv(OUT_DIR / "fact_sales.csv", index=False)
    for k, v in dims.items():
        v.to_csv(OUT_DIR / f"{k}.csv", index=False, date_format="%Y-%m-%d")
    exc = out["excluded"]
    exc[KEY_COLS + ["source_sheet", "exclusion_reason"]].to_csv(OUT_DIR / "excluded_lines.csv", index=False)
    out["log"].to_csv(OUT_DIR / "cleaning_log.csv", index=False)
    return {**out, **dims, "raw": raw}


if __name__ == "__main__":
    res = run()
    print(res["log"].to_string(index=False))
    print({k: len(v) for k, v in res.items() if isinstance(v, pd.DataFrame)})
