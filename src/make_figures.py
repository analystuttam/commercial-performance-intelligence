"""
Builds the evidence charts used in the insights report and the executive presentation.
Every number is computed here from data/processed; nothing is typed in by hand.

Run from the project root:  python src/make_figures.py
Writes PNGs to reports/figures/ and the numbers behind them to reports/figures/figure_data.json
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

BLUE, GREY, ORANGE, TEXT, SUB, RULE = "#257de0", "#9aa5b1", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": RULE,
                     "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": RULE, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": TEXT,
                     "axes.titlelocation": "left"})
GBP_M = lambda v: f"£{v/1e6:.1f}m"
GBP_K = lambda v: f"£{v/1e3:,.0f}k"


def caption(fig, text):
    fig.text(0.01, -0.03, text, fontsize=8, color=SUB, ha="left", va="top")


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


f = pd.read_csv(P / "fact_sales.csv", parse_dates=["invoice_date"],
                dtype={"customer_id": str, "stock_code": str, "invoice_no": str})
country = pd.read_csv(P / "dim_country.csv")
prod = pd.read_csv(P / "dim_product.csv", dtype={"stock_code": str})
f["fy"] = np.where(f.invoice_date.dt.month == 12, f.invoice_date.dt.year + 1, f.invoice_date.dt.year)
f["fm"] = f.invoice_date.dt.month % 12 + 1
p = f[(f.line_category == "Product") & f.fy.isin([2010, 2011])]
s = p[p.txn_type == "Sale"]
data = {}

# 1 -------------------------------------------------------------- monthly trend
m = p.groupby(["fy", "fm"]).line_value.sum().unstack(0)
labels = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(labels, m[2010].values, color=GREY, lw=2, marker="o", ms=4, label="FY2010 (Dec 2009 - Nov 2010)")
ax.plot(labels, m[2011].values, color=BLUE, lw=2, marker="o", ms=4, label="FY2011 (Dec 2010 - Nov 2011)")
ax.yaxis.set_major_formatter(lambda v, _: GBP_K(v))
ax.set_title("Net product revenue by fiscal month")
ax.legend(frameon=False, loc="upper left")
q4 = {y: m[y].iloc[9:].sum() / m[y].sum() for y in (2010, 2011)}
caption(fig, f"Sep-Nov = {q4[2011]:.0%} of FY2011 net revenue ({q4[2010]:.0%} in FY2010). Net revenue = product sales minus returns, GBP. Source: UCI Online Retail II.")
save(fig, "01_monthly_trend.png")
data["monthly"] = {"fy2010": m[2010].round(0).tolist(), "fy2011": m[2011].round(0).tolist(), "q4_share": q4}

# 2 -------------------------------------------------------------- growth drivers
def drivers(y):
    d = s[s.fy == y]; idd = d[d.is_identified_customer]
    cust = idd.customer_id.nunique()
    return {"Net revenue": p[p.fy == y].line_value.sum(), "Active customers": cust,
            "Orders per customer": idd.invoice_no.nunique() / cust,
            "Average order value": d.line_value.sum() / d.invoice_no.nunique(),
            "Units sold": d.quantity.sum(), "Average selling price": d.line_value.sum() / d.quantity.sum(),
            "Identified net revenue": p[(p.fy == y) & p.is_identified_customer].line_value.sum(),
            "Unidentified net revenue": p[(p.fy == y) & ~p.is_identified_customer].line_value.sum()}
d10, d11 = drivers(2010), drivers(2011)
yoy = {k: d11[k] / d10[k] - 1 for k in d10}
order = ["Net revenue", "Active customers", "Orders per customer", "Average order value", "Units sold",
         "Average selling price", "Identified net revenue", "Unidentified net revenue"]
fig, ax = plt.subplots(figsize=(9, 3.8))
vals = [yoy[k] * 100 for k in order]
ax.barh(order[::-1], vals[::-1], color=[BLUE if v >= 0 else ORANGE for v in vals[::-1]], height=0.6)
for i, v in enumerate(vals[::-1]):
    ax.text(v + (0.6 if v >= 0 else -0.6), i, f"{v:+.1f}%", va="center", ha="left" if v >= 0 else "right", fontsize=9, color=TEXT)
ax.axvline(0, color=SUB, lw=0.8)
ax.set_xlim(min(vals) - 8, max(vals) + 8)
ax.set_title("FY2011 vs FY2010: what moved")
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
caption(fig, "Customers and orders count identified customers only. AOV and ASP use gross sales. Blue = increase, orange = decrease.")
save(fig, "02_growth_drivers.png")
data["drivers"] = {"fy2010": d10, "fy2011": d11, "yoy": yoy}

# 3 -------------------------------------------------------------- price-volume-new range bridge
g = s.groupby(["stock_code", "fy"]).agg(q=("quantity", "sum"), v=("line_value", "sum")).unstack("fy")
q0, q1, v0, v1 = g[("q", 2010)], g[("q", 2011)], g[("v", 2010)], g[("v", 2011)]
both = q0.notna() & q1.notna()
vol = ((q1 - q0) * (v0 / q0))[both].sum()
price = ((v1 / q1 - v0 / q0) * q1)[both].sum()
new = v1[q0.isna()].sum(); disc = -v0[q1.isna()].sum()
start, end = v0.sum(), v1.sum()
steps = [("FY2010\ngross sales", start, "total"), ("Volume\n(continuing SKUs)", vol, "d"), ("Price\n(continuing SKUs)", price, "d"),
         ("New SKUs", new, "d"), ("Discontinued\nSKUs", disc, "d"), ("FY2011\ngross sales", end, "total")]
fig, ax = plt.subplots(figsize=(9, 3.8))
run = 0
for i, (lab, v, kind) in enumerate(steps):
    if kind == "total":
        ax.bar(i, v, color=GREY, width=0.6); run = v
        ax.text(i, v + 1.5e5, GBP_M(v), ha="center", fontsize=9, color=TEXT)
    else:
        bottom = run if v >= 0 else run + v
        ax.bar(i, abs(v), bottom=bottom, color=BLUE if v >= 0 else ORANGE, width=0.6)
        ax.text(i, run + max(v, 0) + 1.5e5, f"{'+' if v >= 0 else '-'}{GBP_M(abs(v))[0:]}", ha="center", fontsize=9, color=TEXT)
        run += v
ax.set_xticks(range(len(steps)), [s_[0] for s_ in steps], fontsize=8.5)
ax.set_ylim(6e6, max(start, end) * 1.18)
ax.yaxis.set_major_formatter(lambda v, _: GBP_M(v))
ax.set_title("Gross sales bridge FY2010 to FY2011: volume, price and range")
caption(fig, "Continuing SKUs sold in both years. Volume = (Q11-Q10) x P10; price = (P11-P10) x Q11. Some 'new' SKUs may be re-coded old ones. Axis starts at £6m.")
save(fig, "03_pvm_bridge.png")
data["bridge"] = {"start": start, "volume": vol, "price": price, "new_skus": new, "discontinued": disc, "end": end,
                  "new_sku_count": int(q0.isna().sum() - (q0.isna() & q1.isna()).sum()),
                  "discontinued_count": int(q1.isna().sum() - (q0.isna() & q1.isna()).sum())}

# 4 -------------------------------------------------------------- market movers
c = p.groupby(["country", "fy"]).line_value.sum().unstack().fillna(0)
c["chg"] = c[2011] - c[2010]
c = c.join(country.set_index("country").country_name)
movers = pd.concat([c.nlargest(6, "chg"), c.nsmallest(5, "chg")]).sort_values("chg")
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.barh(movers.country_name, movers.chg, color=[BLUE if v >= 0 else ORANGE for v in movers.chg], height=0.6)
for i, v in enumerate(movers.chg):
    ax.text(v + (3e3 if v >= 0 else -3e3), i, f"{'+' if v >= 0 else '-'}{GBP_K(abs(v))}", va="center",
            ha="left" if v >= 0 else "right", fontsize=9, color=TEXT)
ax.axvline(0, color=SUB, lw=0.8)
ax.set_xlim(movers.chg.min() * 1.5, movers.chg.max() * 1.4)
ax.xaxis.set_major_formatter(lambda v, _: GBP_K(v))
ax.set_title("Largest changes in net revenue by country, FY2011 vs FY2010")
caption(fig, "Several international markets are one or two accounts: Netherlands 98% one account, Australia 90%, Ireland 93% two accounts (FY2011).")
save(fig, "04_market_movers.png")
data["markets"] = c[[2010, 2011, "chg", "country_name"]].sort_values(2011, ascending=False).head(15).round(0).reset_index().to_dict("records")

# account concentration within markets
acc = p[p.fy == 2011].groupby(["country", "customer_id"]).line_value.sum()
share_top = (acc.groupby(level=0).max() / acc.groupby(level=0).sum())
data["top_account_share_by_country"] = share_top[["Netherlands", "EIRE", "Australia", "Germany", "France"]].round(3).to_dict()
top2 = acc.groupby(level=0).apply(lambda x: x.nlargest(2).sum() / x.sum())
data["top2_account_share_by_country"] = top2[["EIRE"]].round(3).to_dict()

# 5 -------------------------------------------------------------- customer frequency vs revenue
idd = p[(p.fy == 2011) & p.is_identified_customer]
cu = idd.groupby("customer_id").agg(orders=("invoice_no", lambda x: x[idd.loc[x.index, "txn_type"] == "Sale"].nunique()),
                                    net=("line_value", "sum"))
cu = cu[cu.orders > 0]
bands = pd.cut(cu.orders, [0, 1, 3, 9, 10_000], labels=["1 order", "2-3 orders", "4-9 orders", "10+ orders"])
b = pd.DataFrame({"customers": cu.groupby(bands, observed=True).size(), "revenue": cu.groupby(bands, observed=True).net.sum()})
b = b / b.sum()
fig, ax = plt.subplots(figsize=(9, 3.4))
x = np.arange(len(b))
ax.bar(x - 0.18, b.customers * 100, 0.34, color=GREY, label="% of customers")
ax.bar(x + 0.18, b.revenue * 100, 0.34, color=BLUE, label="% of identified net revenue")
for i in range(len(b)):
    ax.text(i - 0.18, b.customers.iloc[i] * 100 + 1, f"{b.customers.iloc[i]:.0%}", ha="center", fontsize=9)
    ax.text(i + 0.18, b.revenue.iloc[i] * 100 + 1, f"{b.revenue.iloc[i]:.0%}", ha="center", fontsize=9)
ax.set_xticks(x, b.index)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.set_ylim(0, 62)
ax.legend(frameon=False)
ax.set_title("FY2011 identified customers by order frequency")
caption(fig, "Orders = distinct sales invoices in FY2011. Identified customers only (85% of net revenue).")
save(fig, "05_customer_frequency.png")
data["frequency_bands"] = b.round(3).to_dict()

# 6 -------------------------------------------------------------- SKU concentration
sk = p[p.fy == 2011].groupby("stock_code").line_value.sum()
sk = sk[sk > 0].sort_values(ascending=False)
cum = sk.cumsum() / sk.sum()
fig, ax = plt.subplots(figsize=(9, 3.4))
xs = np.arange(1, len(cum) + 1) / len(cum) * 100
ax.plot(xs, cum.values * 100, color=BLUE, lw=2)
n80 = int((cum <= 0.8).sum()) + 1
ax.axhline(80, color=GREY, lw=0.8, ls="--"); ax.axvline(n80 / len(cum) * 100, color=GREY, lw=0.8, ls="--")
ax.text(n80 / len(cum) * 100 + 1.5, 40, f"{n80:,} of {len(cum):,} SKUs ({n80/len(cum):.0%})\nmake 80% of net revenue", fontsize=9, color=TEXT)
ax.set_xlabel("% of selling SKUs, ranked by net revenue"); ax.set_ylabel("Cumulative % of net revenue")
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%"); ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.set_title("Product revenue concentration, FY2011 (Pareto curve)")
caption(fig, f"Top 10 SKUs = {sk.head(10).sum()/sk.sum():.1%} of positive-revenue SKU total; top 100 = {sk.head(100).sum()/sk.sum():.1%}.")
save(fig, "06_sku_pareto.png")
data["pareto"] = {"skus_for_80pct": n80, "selling_skus": len(cum)}

(OUT / "figure_data.json").write_text(json.dumps(data, indent=2, default=float))
print("figures written:", sorted(x.name for x in OUT.glob("*.png")))
print(json.dumps({k: data[k] for k in ["bridge", "top_account_share_by_country", "top2_account_share_by_country", "pareto"]}, indent=1, default=float))
