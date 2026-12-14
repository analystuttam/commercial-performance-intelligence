"""
Independent Python calculation of the headline KPIs, used to validate the SQL results
and the DAX measures in Power BI (they must match to the rounding shown).

Run from the project root:  python src/kpi_reference.py
Writes: reports/kpi_reference.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"


def load():
    f = pd.read_csv(P / "fact_sales.csv", parse_dates=["invoice_date"],
                    dtype={"customer_id": str, "stock_code": str, "invoice_no": str})
    f["fiscal_year"] = np.where(f.invoice_date.dt.month == 12, f.invoice_date.dt.year + 1, f.invoice_date.dt.year)
    country = pd.read_csv(P / "dim_country.csv")
    cust = pd.read_csv(P / "dim_customer.csv", dtype={"customer_id": str}, parse_dates=["first_purchase_date"])
    return f, country, cust


def kpis(f, country, cust, start, end):
    d = f[(f.invoice_date >= start) & (f.invoice_date <= end)]
    allp = d[d.line_category == "Product"]
    s, r = allp[allp.txn_type == "Sale"], allp[allp.txn_type == "Return"]
    ident_s = s[s.is_identified_customer]
    gross, returns = s.line_value.sum(), -r.line_value.sum()
    net = gross - returns
    ident_net = allp[allp.is_identified_customer].line_value.sum()
    customers = ident_s.customer_id.nunique()
    orders_by_c = ident_s.groupby("customer_id").invoice_no.nunique()
    by_cust = allp[allp.is_identified_customer].groupby("customer_id").line_value.sum().sort_values(ascending=False)
    by_sku = allp.groupby("stock_code").line_value.sum()
    selling = by_sku[by_sku > 0].sort_values(ascending=False)
    first = cust.set_index("customer_id").first_purchase_date
    active_ids = ident_s.customer_id.unique()
    new = ((first.reindex(active_ids) >= start) & (first.reindex(active_ids) <= end)).sum()
    intl = allp.merge(country, on="country")
    return {
        "Gross Sales": gross, "Returns Value": returns, "Net Revenue": net,
        "Return Rate %": returns / gross,
        "Other Invoiced Lines": d[d.line_category != "Product"].line_value.sum(),
        "Total Invoiced (Reconciliation)": d.line_value.sum(),
        "Units Sold (Net)": allp.quantity.sum(), "Gross Units": s.quantity.sum(),
        "Orders": s.invoice_no.nunique(), "Average Order Value": gross / s.invoice_no.nunique(),
        "Average Selling Price": gross / s.quantity.sum(), "Active SKUs": s.stock_code.nunique(),
        "Active Customers": customers, "Identified Net Revenue": ident_net,
        "Revenue per Customer": ident_net / customers,
        "Orders per Customer": ident_s.invoice_no.nunique() / customers,
        "Unidentified Revenue %": (net - ident_net) / net,
        "Repeat Customers": int((orders_by_c >= 2).sum()),
        "Repeat Customer Rate %": (orders_by_c >= 2).mean(),
        "New Customers": int(new), "Returning Customers": customers - int(new),
        "Top 10 Customer Share %": by_cust.head(10).sum() / ident_net,
        "International Revenue %": intl.loc[~intl.is_domestic, "line_value"].sum() / net,
        "Top 20% SKU Revenue Share %": selling.head(int(len(selling) * 0.2)).sum() / net,
    }


def main():
    f, country, cust = load()
    periods = {"FY2010 (Dec 2009 - Nov 2010)": ("2009-12-01", "2010-11-30"),
               "FY2011 (Dec 2010 - Nov 2011)": ("2010-12-01", "2011-11-30"),
               "All data (1 Dec 2009 - 9 Dec 2011)": ("2009-12-01", "2011-12-09")}
    out = pd.DataFrame({k: kpis(f, country, cust, pd.Timestamp(a), pd.Timestamp(b)) for k, (a, b) in periods.items()})
    fy10, fy11 = out.iloc[:, 0], out.iloc[:, 1]
    out.loc["Net Revenue LY", out.columns[1]] = fy10["Net Revenue"]
    out.loc["Net Revenue YoY %", out.columns[1]] = fy11["Net Revenue"] / fy10["Net Revenue"] - 1
    out.loc["Active Customers YoY %", out.columns[1]] = fy11["Active Customers"] / fy10["Active Customers"] - 1
    out.loc["Average Order Value YoY %", out.columns[1]] = fy11["Average Order Value"] / fy10["Average Order Value"] - 1
    out.loc["Gross Units YoY %", out.columns[1]] = fy11["Gross Units"] / fy10["Gross Units"] - 1
    out.loc["Average Selling Price YoY %", out.columns[1]] = fy11["Average Selling Price"] / fy10["Average Selling Price"] - 1
    (ROOT / "reports").mkdir(exist_ok=True)
    out.index.name = "kpi"
    out.round(4).to_csv(ROOT / "reports" / "kpi_reference.csv")
    return out


if __name__ == "__main__":
    pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
    print(main().to_string())
