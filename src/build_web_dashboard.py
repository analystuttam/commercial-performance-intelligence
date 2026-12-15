"""
Builds the free, live web dashboard: docs/index.html (one self-contained file: data, CSS and JS inline, no external calls).
Host it with GitHub Pages: repo Settings > Pages > Deploy from branch > main /docs.
Run from the project root after src/cleaning.py:   python src/build_web_dashboard.py
Every number is computed here from data/processed; nothing is typed in by hand except the written findings.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
OUT = ROOT / "docs" / "index.html"
FY10, FY11 = ("2009-12-01", "2010-11-30"), ("2010-12-01", "2011-11-30")


def r(x, n=2):
    return None if pd.isna(x) else round(float(x), n)


def load():
    f = pd.read_csv(P / "fact_sales.csv", parse_dates=["invoice_date"],
                    dtype={"customer_id": str, "stock_code": str, "invoice_no": str})
    f["fiscal_year"] = np.where(f.invoice_date.dt.month == 12, f.invoice_date.dt.year + 1, f.invoice_date.dt.year)
    f["month"] = f.invoice_date.dt.strftime("%Y-%m")
    country = pd.read_csv(P / "dim_country.csv")
    f = f.merge(country[["country", "region"]], on="country", how="left")
    f["region_ui"] = np.where(f.country == "United Kingdom", "United Kingdom", f.region)
    prod = pd.read_csv(P / "dim_product.csv", dtype={"stock_code": str})
    cust = pd.read_csv(P / "dim_customer.csv", dtype={"customer_id": str})
    return f[f.line_category == "Product"].copy(), prod, cust


def period_kpis(p):
    s, rt = p[p.txn_type == "Sale"], p[p.txn_type == "Return"]
    gross, returns = s.line_value.sum(), -rt.line_value.sum()
    net = gross - returns
    ident = p[p.is_identified_customer].line_value.sum()
    ids = s[s.is_identified_customer]
    opc = ids.groupby("customer_id").invoice_no.nunique()
    by_c = p[p.is_identified_customer].groupby("customer_id").line_value.sum().sort_values(ascending=False)
    by_sku = p.groupby("stock_code").line_value.sum()
    sell = by_sku[by_sku > 0].sort_values(ascending=False)
    intl = p.loc[p.country != "United Kingdom", "line_value"].sum()
    return dict(net=net, gross=gross, ret=returns / gross, ident=ident, cust=ids.customer_id.nunique(),
                rep=(opc >= 2).mean(), rpc=ident / ids.customer_id.nunique(), top10=by_c.head(10).sum() / ident,
                skus=s.stock_code.nunique(), top20sku=sell.head(int(len(sell) * 0.2)).sum() / net, intl=intl / net)


def monthly(p):
    rows = []
    for reg, g in [("All regions", p)] + list(p.groupby("region_ui")):
        for m, d in g.groupby("month"):
            s, rt = d[d.txn_type == "Sale"], d[d.txn_type == "Return"]
            gross, returns = s.line_value.sum(), -rt.line_value.sum()
            rows.append([reg, m, r(gross - returns), r(gross), r(returns), int(s.invoice_no.nunique()),
                         int(s.quantity.sum()), r(d.loc[~d.is_identified_customer, "line_value"].sum())])
    return rows


def main():
    p, prod, cust = load()
    p10 = p[p.invoice_date.between(*FY10)]
    p11 = p[p.invoice_date.between(*FY11)]
    k10, k11 = period_kpis(p10), period_kpis(p11)
    kpi = {f"{k}{y}": r(v, 6) for y, kk in (("10", k10), ("11", k11)) for k, v in kk.items()}
    kpi = {k.replace("top10", "top10_").replace("top10_10", "top10_10"): v for k, v in kpi.items()}

    # Gross-sales bridge: continuing SKUs split into volume and price, plus new and discontinued SKUs
    s10 = p10[p10.txn_type == "Sale"].groupby("stock_code").agg(v=("line_value", "sum"), q=("quantity", "sum"))
    s11 = p11[p11.txn_type == "Sale"].groupby("stock_code").agg(v=("line_value", "sum"), q=("quantity", "sum"))
    both = s10.join(s11, lsuffix="0", rsuffix="1", how="inner")
    both = both[(both.q0 > 0) & (both.q1 > 0)]
    vol = ((both.q1 - both.q0) * both.v0 / both.q0).sum()
    price = (both.v1 - both.q1 * both.v0 / both.q0).sum()
    new = s11.loc[~s11.index.isin(s10.index), "v"].sum()
    gone = -s10.loc[~s10.index.isin(s11.index), "v"].sum()
    other = (s11.v.sum() - s10.v.sum()) - (vol + price + new + gone)
    pvm = [["Continuing SKUs: volume", r(vol)], ["Continuing SKUs: price", r(price)],
           ["New SKUs (first sold FY2011)", r(new)], ["Discontinued SKUs", r(gone)]]
    if abs(other) > 1:
        pvm.append(["Other (SKUs with zero units in a year)", r(other)])

    pp = p.merge(prod[["stock_code", "product_description", "product_group", "abc_class"]], on="stock_code", how="left")
    pg = pp[pp.fiscal_year.isin([2010, 2011])].pivot_table(index="product_group", columns="fiscal_year", values="line_value", aggfunc="sum")
    pg = pg[pg.index != "Other"].sort_values(2011, ascending=False)
    groups = [[g, r(a), r(b)] for g, a, b in zip(pg.index, pg[2010], pg[2011])]

    pp11, pp10 = pp[pp.fiscal_year == 2011], pp[pp.fiscal_year == 2010]
    sku = pp11.groupby(["stock_code", "product_description", "product_group", "abc_class"]).line_value.sum().sort_values(ascending=False).head(25)
    ly = pp10.groupby("stock_code").line_value.sum()
    g11 = pp11[pp11.txn_type == "Sale"].groupby("stock_code").line_value.sum()
    rt11 = -pp11[pp11.txn_type == "Return"].groupby("stock_code").line_value.sum()
    skus = []
    for (code, desc, grp, abc), v in sku.items():
        l = ly.get(code, np.nan)
        skus.append([code, str(desc).title(), grp, abc, r(v), r(l), r(v / l - 1, 4) if l and l > 0 else None, r(rt11.get(code, 0) / g11.get(code, np.nan), 4)])

    def country_stats(d):
        g = d.groupby("country").line_value.sum()
        acc = d[d.is_identified_customer].groupby(["country", "customer_id"]).line_value.sum()
        top = acc.groupby(level=0).max() / g
        n = d[d.is_identified_customer & (d.txn_type == "Sale")].groupby("country").customer_id.nunique()
        return g, top, n
    c11, top11, n11 = country_stats(p11)
    c10, _, _ = country_stats(p10)
    reg = p.drop_duplicates("country").set_index("country").region
    countries = []
    for c in c11.sort_values(ascending=False).index:
        l = c10.get(c, np.nan)
        countries.append([c, r(c11[c]), r(l), r(c11[c] / l - 1, 4) if l and l > 0 else None, int(n11.get(c, 0)), r(top11.get(c, np.nan), 4), reg.get(c)])
    rt = p[p.fiscal_year.isin([2010, 2011])].pivot_table(index="region_ui", columns="fiscal_year", values="line_value", aggfunc="sum").sort_values(2011, ascending=False)
    region_tot = [[g, r(a), r(b)] for g, a, b in zip(rt.index, rt[2010], rt[2011]) if b > 10_000]

    seg = cust[cust.customer_segment.isin(["Loyal (10+ orders)", "Repeat (2-9 orders)", "One-time", "At Risk (6-12m)", "Lapsed (>12m)"])]
    seg = seg.groupby("customer_segment").agg(n=("customer_id", "size"), rev=("lifetime_net_revenue", "sum"))
    order = ["Loyal (10+ orders)", "Repeat (2-9 orders)", "One-time", "At Risk (6-12m)", "Lapsed (>12m)"]
    segments = [[s, int(seg.loc[s, "n"]), r(seg.loc[s, "rev"])] for s in order]

    ids11 = p11[p11.is_identified_customer]
    opc = ids11[ids11.txn_type == "Sale"].groupby("customer_id").invoice_no.nunique()
    rev = ids11.groupby("customer_id").line_value.sum().reindex(opc.index)
    band = pd.cut(opc, [0, 1, 4, 9, 10_000], labels=["1 order", "2-4 orders", "5-9 orders", "10+ orders"])
    fq = pd.DataFrame({"band": band, "rev": rev}).groupby("band", observed=False).agg(n=("rev", "size"), rev=("rev", "sum"))
    freq = [[b, r(fq.loc[b, "n"] / fq.n.sum(), 4), r(fq.loc[b, "rev"] / fq.rev.sum(), 4)] for b in fq.index]

    ids = p[p.is_identified_customer & (p.txn_type == "Sale")]
    summer = ids[ids.invoice_date.between("2011-06-01", "2011-08-31")].customer_id.unique()
    autumn = set(ids[ids.invoice_date.between("2011-09-01", "2011-11-30")].customer_id.unique())
    q = [c for c in summer if c not in autumn]
    qspend = ids[ids.customer_id.isin(q) & ids.invoice_date.between("2011-06-01", "2011-08-31")].groupby("customer_id").line_value.sum()
    qc = cust.set_index("customer_id").loc[q].assign(summer=qspend).sort_values("lifetime_net_revenue", ascending=False).head(30)
    quiet = [[i, row.primary_country, int(row.lifetime_orders), r(row.lifetime_net_revenue), r(row.summer), row.last_purchase_date] for i, row in qc.iterrows()]

    data = {"kpi": kpi, "regions": ["All regions"] + [x[0] for x in region_tot],
            "monthly_cols": ["region", "month", "net", "gross", "returns", "orders", "units", "unident_net"],
            "monthly": monthly(p), "pvm": pvm, "groups": groups, "skus": skus, "countries": countries,
            "region_tot": region_tot, "segments": segments, "freq": freq, "quiet": quiet,
            "quiet_n": len(q), "quiet_value": r(qspend.sum()), "findings": FINDINGS, "opps": OPPS}
    html = TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")
    print({k: kpi[k] for k in ("net10", "net11", "cust11", "rep11", "top10_11")}, "quiet", len(q), r(qspend.sum()), pvm)


FINDINGS = [
    ["1. Growth is thin and comes from range and mix, not volume", "Net revenue grew 1.5% while units fell 8%. New products, which sell at higher prices, made up for continuing products losing volume. Action: track revenue from products launched in the last 12 months as its own KPI."],
    ["2. All net growth sits in orders with no Customer ID", "Identified-customer revenue fell 2.5% while unidentified revenue grew 32%, to 15.1% of the total. Action: find out why Customer ID is blank, make it mandatory for trade orders, and keep this share on the executive page."],
    ["3. The year is decided in September to November", "Sep–Nov produced 37.7% of FY2011 net revenue. Action: seasonal monthly targets, stock for A-class products committed before September, and account reviews in July and August."],
    ["4. Heavy UK dependence; some international markets are really one account", "The UK is 84% of revenue. France and Germany grew across many accounts, while Netherlands, Ireland and Australia depend on one or two accounts. Action: manage those three as key accounts and invest market development in France and Germany."],
    ["5. A few accounts carry the business", "The top 1% of identified accounts (43) produced 30% of identified revenue. Losing a handful would cost more than all of FY2011's growth. Action: a key-account programme for the top 50 with an early warning when rolling 3-month revenue falls more than 25% vs last year."],
    ["6. First-time buyers rarely become regulars", "36% of FY2011 customers placed only one order. Action: a second-order programme within 30 days of the first order."],
    ["7. 620 accounts went quiet in the peak season", "They spent £262k in Jun–Aug 2011 and then placed no order in Sep–Nov. Action: give Sales the list (Customers tab), ranked by lifetime revenue, and track the win-back rate."],
    ["8. Returns are low, with spikes worth explaining", "Return rate was 2.4% in FY2011. April 2011 (6.5%) and two top sellers stand out. Action: a quality and logistics review of those items."],
]
OPPS = [
    [1, "Win back the 620 accounts that missed the peak", "Strong", "£262k spent in the prior 3 months"],
    [2, "Key-account programme for the top 50 accounts", "Strong", "Top 1% = 30% of identified revenue"],
    [3, "Fix Customer ID capture before trusting customer KPIs", "Strong (data)", "15.1% of revenue unattributed"],
    [4, "Expand in France and Germany", "Medium", "+£84k combined, accounts +71"],
    [5, "Second-order conversion for one-time buyers", "Medium", "1,550 one-order customers in FY2011"],
    [6, "New-product pipeline as a managed KPI", "Medium", "New SKUs = £1.97m of FY2011 gross sales"],
]

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Commercial Performance Intelligence Dashboard</title>
<meta name="description" content="Interactive commercial performance dashboard for an online wholesaler: net revenue vs last year, growth drivers, products, markets, customers, a win-back list and recommendations. Built with Python, SQL and Power BI.">
<style>
.viz-root{color-scheme:light;--bg:#f6f7f9;--surface:#ffffff;--ink:#191919;--muted:#666666;--rule:#e3e6ea;--grid:#eef0f3;
  --s1:#257de0;--s2:#f47230;--ctx:#9aa5b1;--ctx2:#cfd6de;--bad:#c8372d;--heat0:#f3f8fe;--heat1:#0f4c92;--tip:#191919;--tipink:#fff}
@media (prefers-color-scheme: dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--bg:#121314;--surface:#1c1d1f;--ink:#efefef;--muted:#9c9c9c;--rule:#2e3033;--grid:#26282b;
  --s1:#338ced;--s2:#e76624;--ctx:#6b7480;--ctx2:#3a4048;--heat0:#1f2a36;--heat1:#6fb0f5;--tip:#efefef;--tipink:#191919}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--bg:#121314;--surface:#1c1d1f;--ink:#efefef;--muted:#9c9c9c;--rule:#2e3033;--grid:#26282b;
  --s1:#338ced;--s2:#e76624;--ctx:#6b7480;--ctx2:#3a4048;--heat0:#1f2a36;--heat1:#6fb0f5;--tip:#efefef;--tipink:#191919}
*{box-sizing:border-box}
body{margin:0}
.viz-root{font-family:"Segoe UI",system-ui,-apple-system,Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--ink);min-height:100vh;font-size:14px}
header{padding:20px 28px 0;max-width:1320px;margin:0 auto}
h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--muted);font-size:13px;margin:0}
nav{display:flex;gap:4px;flex-wrap:wrap;margin:16px 0 0;border-bottom:1px solid var(--rule)}
nav button{background:none;border:0;border-bottom:2px solid transparent;color:var(--muted);padding:9px 12px;font:inherit;cursor:pointer}
nav button[aria-selected="true"]{color:var(--ink);border-bottom-color:var(--s1);font-weight:600}
main{max-width:1320px;margin:0 auto;padding:16px 28px 40px}
.bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.bar label{color:var(--muted);font-size:12px}
select,input[type=search]{font:inherit;padding:5px 8px;border:1px solid var(--rule);border-radius:6px;background:var(--surface);color:var(--ink)}
.q{color:var(--muted);margin:0 0 12px;font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:12px}
.tile{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:12px 14px}
.tile .l{color:var(--muted);font-size:12px}.tile .v{font-size:24px;font-weight:600;margin-top:4px}.tile .n{color:var(--muted);font-size:11px;margin-top:2px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:12px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:14px 16px;min-width:0}
.card h3{font-size:14px;margin:0 0 2px}.card .cap{color:var(--muted);font-size:12px;margin:0 0 8px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--muted);margin:0 0 4px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
svg{display:block;width:100%;height:auto;overflow:visible}
svg text{fill:var(--muted);font-size:11px}
svg .val{fill:var(--ink)}
.gridline{stroke:var(--grid)}
.axis{stroke:var(--rule)}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{padding:6px 8px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}
th{color:var(--muted);font-weight:600;cursor:pointer;position:sticky;top:0;background:var(--surface)}
td:first-child,th:first-child{text-align:left}
td.l,th.l{text-align:left}
.scroll{max-height:420px;overflow:auto}
.note{background:var(--surface);border:1px solid var(--rule);border-left:3px solid var(--s1);border-radius:6px;padding:12px 14px;margin-bottom:12px}
.note b{display:block;margin-bottom:4px}
.decision{font-size:20px;font-weight:700}
#tip{position:fixed;pointer-events:none;background:var(--tip);color:var(--tipink);padding:6px 9px;border-radius:6px;font-size:12px;opacity:0;transition:opacity .08s;z-index:10;max-width:280px}
footer{color:var(--muted);font-size:12px;max-width:1320px;margin:0 auto;padding:0 28px 30px}
.hidden{display:none}
.toggle{margin-left:auto}
ul.f{margin:6px 0 0 18px;padding:0}ul.f li{margin-bottom:6px}
</style>
</head>
<body>
<div class="viz-root">
<header>
  <h1>Commercial Performance Intelligence Dashboard</h1>
  <p class="sub">UK online giftware wholesaler · FY2011 (Dec 2010 – Nov 2011) vs FY2010 · net revenue = product sales − returns (GBP) · public data · built from the project's Python + SQL pipeline</p>
  <nav role="tablist" id="tabs"></nav>
</header>
<main id="main"></main>
<footer>Data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository, doi:10.24432/C5CG6D (CC BY 4.0). Revenue only: the data has no costs, so nothing here is profit or margin. Author: Uttam Kumar. Source code, SQL, notebook and the Power BI project are in this repository.</footer>
<div id="tip" role="status"></div>
</div>
<script>
const D = __DATA__;
const $ = s => document.querySelector(s);
const css = v => getComputedStyle(document.querySelector('.viz-root')).getPropertyValue(v).trim();
const fmt = {
  int: v => v == null ? '–' : Math.round(v).toLocaleString('en-US'),
  pct: (v, d = 1) => v == null ? '–' : (v * 100).toFixed(d) + '%',
  spct: (v, d = 2) => v == null ? '–' : (v >= 0 ? '+' : '') + (v * 100).toFixed(d) + '%',
  dec: (v, d = 2) => (v == null || !Number.isFinite(v)) ? '–' : v.toFixed(d)
};
const tip = $('#tip');
function showTip(e, html) { tip.innerHTML = html; tip.style.opacity = 1; tip.style.left = Math.min(e.clientX + 14, innerWidth - 290) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; }
function hideTip() { tip.style.opacity = 0; }
const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs = {}, parent) { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; }
function svgBox(container, w, h) { const s = el('svg', { viewBox: `0 0 ${w} ${h}`, role: 'img' }); container.appendChild(s); return s; }
function niceMax(v) { if (v <= 0) return 1; const p = Math.pow(10, Math.floor(Math.log10(v))); const n = v / p; return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p; }

/* Vertical columns, optionally stacked. series: [{name,color,values}] */
function columns(container, labels, series, { h = 260, yfmt = fmt.int, tipfmt, stacked = false, labelEvery = 1 } = {}) {
  const W = 620, H = h, L = 54, R = 8, T = 10, B = 34;
  const s = svgBox(container, W, H);
  const totals = labels.map((_, i) => stacked ? series.reduce((a, se) => a + (se.values[i] || 0), 0) : Math.max(...series.map(se => se.values[i] || 0)));
  const ymax = niceMax(Math.max(...totals));
  const y = v => T + (H - T - B) * (1 - v / ymax);
  for (let t = 0; t <= 4; t++) { const v = ymax * t / 4; el('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'gridline' }, s); el('text', { x: L - 6, y: y(v) + 4, 'text-anchor': 'end' }, s).textContent = yfmt(v); }
  const bw = (W - L - R) / labels.length; const nb = stacked ? 1 : series.length; const inner = Math.max(2, bw * 0.72 / nb);
  labels.forEach((lab, i) => {
    let base = 0;
    series.forEach((se, j) => {
      const v = se.values[i] || 0; const x = L + i * bw + (bw - inner * nb) / 2 + (stacked ? 0 : j * inner);
      const y0 = stacked ? y(base + v) : y(v); const hh = stacked ? y(base) - y(base + v) : y(0) - y(v);
      const r = el('rect', { x, y: y0, width: Math.max(1, inner - (stacked ? 0 : 2)), height: Math.max(0, hh - (stacked && base > 0 ? 1 : 0)), fill: se.color, rx: 1.5 }, s);
      base += v;
    });
    const hit = el('rect', { x: L + i * bw, y: T, width: bw, height: H - T - B, fill: 'transparent' }, s);
    hit.addEventListener('mousemove', e => showTip(e, `<b>${lab}</b><br>` + series.map(se => `${se.name}: ${(tipfmt || yfmt)(se.values[i])}`).join('<br>')));
    hit.addEventListener('mouseleave', hideTip);
    if (i % labelEvery === 0) el('text', { x: L + i * bw + bw / 2, y: H - B + 14, 'text-anchor': 'middle' }, s).textContent = lab;
  });
  el('line', { x1: L, x2: W - R, y1: y(0), y2: y(0), class: 'axis' }, s);
}

/* Lines with crosshair tooltip */
function lines(container, labels, series, { h = 240, yfmt = fmt.int, ymin = 0, labelEvery = 1 } = {}) {
  const W = 620, H = h, L = 54, R = 10, T = 10, B = 34;
  const s = svgBox(container, W, H);
  const all = series.flatMap(se => se.values.filter(v => v != null));
  const ymax = ymin === 'auto' ? Math.max(...all) * 1.03 : niceMax(Math.max(...all)); const lo = ymin === 'auto' ? Math.min(...all) * 0.97 : ymin;
  const y = v => T + (H - T - B) * (1 - (v - lo) / (ymax - lo));
  const x = i => L + (W - L - R) * (labels.length === 1 ? 0.5 : i / (labels.length - 1));
  for (let t = 0; t <= 4; t++) { const v = lo + (ymax - lo) * t / 4; el('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'gridline' }, s); el('text', { x: L - 6, y: y(v) + 4, 'text-anchor': 'end' }, s).textContent = yfmt(v); }
  labels.forEach((lab, i) => { if (i % labelEvery === 0) el('text', { x: x(i), y: H - B + 14, 'text-anchor': 'middle' }, s).textContent = lab; });
  series.forEach(se => {
    const d = se.values.map((v, i) => v == null ? null : `${x(i)},${y(v)}`).filter(Boolean).join(' L');
    el('path', { d: 'M' + d, fill: 'none', stroke: se.color, 'stroke-width': 2, 'stroke-linejoin': 'round' }, s);
  });
  const cross = el('line', { y1: T, y2: H - B, stroke: css('--ctx'), 'stroke-dasharray': '3 3', opacity: 0 }, s);
  const dots = series.map(se => el('circle', { r: 4, fill: se.color, stroke: css('--surface'), 'stroke-width': 2, opacity: 0 }, s));
  const hit = el('rect', { x: L, y: T, width: W - L - R, height: H - T - B, fill: 'transparent' }, s);
  hit.addEventListener('mousemove', e => {
    const pt = s.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(s.getScreenCTM().inverse());
    const i = Math.max(0, Math.min(labels.length - 1, Math.round((p.x - L) / ((W - L - R) / Math.max(1, labels.length - 1)))));
    cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('opacity', 1);
    series.forEach((se, j) => { const v = se.values[i]; if (v != null) { dots[j].setAttribute('cx', x(i)); dots[j].setAttribute('cy', y(v)); dots[j].setAttribute('opacity', 1); } });
    showTip(e, `<b>${labels[i]}</b><br>` + series.map(se => `${se.name}: ${yfmt(se.values[i])}`).join('<br>'));
  });
  hit.addEventListener('mouseleave', () => { hideTip(); cross.setAttribute('opacity', 0); dots.forEach(d => d.setAttribute('opacity', 0)); });
}

/* Horizontal bars with direct value labels */
function hbars(container, rows, { fmtv = fmt.int, color = () => css('--s1'), tipf, labelW = 170, rowH = 26, max } = {}) {
  const W = 620, L = labelW, R = 70, H = rows.length * rowH + 8;
  const s = svgBox(container, W, H);
  const m = max || Math.max(...rows.map(r => r.v));
  rows.forEach((r, i) => {
    const yy = 4 + i * rowH; const w = Math.max(1, (W - L - R) * r.v / m);
    el('text', { x: L - 8, y: yy + rowH / 2 + 4, 'text-anchor': 'end' }, s).textContent = r.label;
    el('rect', { x: L, y: yy + 4, width: w, height: rowH - 10, rx: 2, fill: color(r, i) }, s);
    const t = el('text', { x: L + w + 6, y: yy + rowH / 2 + 4, class: 'val' }, s); t.textContent = fmtv(r.v);
    const hit = el('rect', { x: 0, y: yy, width: W, height: rowH, fill: 'transparent' }, s);
    hit.addEventListener('mousemove', e => showTip(e, tipf ? tipf(r) : `<b>${r.label}</b><br>${fmtv(r.v)}`)); hit.addEventListener('mouseleave', hideTip);
  });
}

function table(container, cols, rows, { sortable = true, scroll = false } = {}) {
  const wrap = document.createElement('div'); if (scroll) wrap.className = 'scroll';
  const t = document.createElement('table'); const th = document.createElement('thead'); const tb = document.createElement('tbody');
  let sortCol = -1, asc = true;
  const render = () => { tb.innerHTML = ''; rows.forEach(r => { const tr = document.createElement('tr'); cols.forEach((c, j) => { const td = document.createElement('td'); td.textContent = c.f ? c.f(r[j]) : r[j]; if (c.l) td.className = 'l'; tr.appendChild(td); }); tb.appendChild(tr); }); };
  const hr = document.createElement('tr');
  cols.forEach((c, j) => { const h = document.createElement('th'); h.textContent = c.h; if (c.l) h.className = 'l'; if (sortable) h.onclick = () => { asc = sortCol === j ? !asc : false; sortCol = j; rows.sort((a, b) => (a[j] > b[j] ? 1 : a[j] < b[j] ? -1 : 0) * (asc ? 1 : -1)); render(); }; hr.appendChild(h); });
  th.appendChild(hr); t.appendChild(th); t.appendChild(tb); wrap.appendChild(t); container.appendChild(wrap); render();
  return { setRows: r => { rows = r; render(); } };
}

function card(parent, title, cap) { const c = document.createElement('div'); c.className = 'card'; c.innerHTML = `<h3>${title}</h3>` + (cap ? `<p class="cap">${cap}</p>` : ''); parent.appendChild(c); return c; }
function legend(parent, items) { const l = document.createElement('div'); l.className = 'legend'; l.innerHTML = items.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join(''); parent.appendChild(l); }
function tiles(parent, items) { const t = document.createElement('div'); t.className = 'tiles'; t.innerHTML = items.map(([l, v, n]) => `<div class="tile"><div class="l">${l}</div><div class="v">${v}</div>${n ? `<div class="n">${n}</div>` : ''}</div>`).join(''); parent.appendChild(t); return t; }
function grid(parent) { const g = document.createElement('div'); g.className = 'grid'; parent.appendChild(g); return g; }
function para(parent, cls, html) { const p = document.createElement('div'); p.className = cls; p.innerHTML = html; parent.appendChild(p); return p; }
const K = D.kpi;
const MC = D.monthly_cols; const M = D.monthly.map(r => Object.fromEntries(MC.map((c, i) => [c, r[i]])));
const REGIONS = D.regions;
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const short = m => { const [y, mo] = m.split('-'); return MON[+mo - 1] + ' ' + y.slice(2); };
const gbp = v => v == null ? '–' : '£' + Math.round(v).toLocaleString('en-GB');
const gbpM = v => '£' + (v / 1e6).toFixed(2) + 'm';
const gbpK = v => '£' + (v / 1e3).toFixed(0) + 'k';
const fy = m => { const [y, mo] = m.split('-').map(Number); return mo === 12 ? y + 1 : y; };
const chg = (a, b, d = 1) => { if (!b) return '–'; const v = a / b - 1; return (v >= 0 ? '▲ +' : '▼ ') + (v * 100).toFixed(d) + '% vs FY2010'; };
const pts = (a, b) => { const v = (a - b) * 100; return (v >= 0 ? '▲ +' : '▼ ') + v.toFixed(1) + ' pts vs FY2010'; };

const PAGES = {
  'Overview': root => {
    para(root, 'q', 'Are we growing, and what is driving it? FY2011 (Dec 2010 – Nov 2011) against FY2010.');
    para(root, 'bar', `<label for="rg">Region</label><select id="rg">${REGIONS.map(s => `<option>${s}</option>`).join('')}</select>`);
    const tl = document.createElement('div'); root.appendChild(tl);
    const g = grid(root);
    const c1 = card(g, 'Net revenue by fiscal month: FY2011 vs FY2010', 'Sep – Nov carries over a third of the year.');
    const c2 = card(g, 'Monthly net revenue, Dec 2009 – Nov 2011', 'Hover for gross sales, returns and orders.');
    const draw = () => {
      const rg = $('#rg').value; const rows = M.filter(r => r.region === rg && fy(r.month) <= 2011);
      const y = (f, yr) => rows.filter(r => fy(r.month) === yr).reduce((a, r) => a + r[f], 0);
      const n11 = y('net', 2011), n10 = y('net', 2010), o11 = y('orders', 2011), o10 = y('orders', 2010);
      const g11 = y('gross', 2011), g10 = y('gross', 2010), u11 = y('units', 2011), u10 = y('units', 2010);
      const un11 = y('unident_net', 2011), un10 = y('unident_net', 2010);
      tl.innerHTML = ''; tiles(tl, [
        ['Net revenue FY2011', gbpM(n11), chg(n11, n10)],
        ['Orders', fmt.int(o11), chg(o11, o10)],
        ['Average order value', '£' + (g11 / o11).toFixed(2), chg(g11 / o11, g10 / o10)],
        ['Units sold (gross)', (u11 / 1e6).toFixed(2) + 'm', chg(u11, u10)],
        ['Avg selling price', '£' + (g11 / u11).toFixed(2), chg(g11 / u11, g10 / u10)],
        ['Unidentified revenue', fmt.pct(un11 / n11), pts(un11 / n11, un10 / n10)]]);
      [c1, c2].forEach(c => c.querySelectorAll('svg,.legend').forEach(n => n.remove()));
      const fmonths = [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
      const val = (yr, mo) => { const key = (mo === 12 ? yr - 1 : yr) + '-' + String(mo).padStart(2, '0'); const r = rows.find(x => x.month === key); return r ? r.net : null; };
      legend(c1, [['FY2011', css('--s1')], ['FY2010', css('--ctx')]]);
      lines(c1, fmonths.map(m => MON[m - 1]), [{ name: 'FY2011', color: css('--s1'), values: fmonths.map(m => val(2011, m)) }, { name: 'FY2010', color: css('--ctx'), values: fmonths.map(m => val(2010, m)) }], { yfmt: gbpK });
      columns(c2, rows.map(r => short(r.month)), [{ name: 'Net revenue', color: css('--s1'), values: rows.map(r => r.net) }], { yfmt: gbpK, labelEvery: 3 });
      c2.querySelectorAll('rect[fill="transparent"]').forEach((h, i) => { const r = rows[i]; h.addEventListener('mousemove', e => showTip(e, `<b>${short(r.month)}</b><br>Net revenue ${gbp(r.net)}<br>Gross sales ${gbp(r.gross)}<br>Returns ${gbp(r.returns)}<br>Orders ${fmt.int(r.orders)}`)); });
    };
    $('#rg').onchange = draw; draw();
    const g2 = grid(root);
    const c3 = card(g2, 'Where the gross-sales change came from (FY2011 vs FY2010)', 'Continuing products lost volume. New products made up the gap.');
    const sgn = new Map(D.pvm.map(([l, v]) => [Math.abs(v), v]));
    hbars(c3, D.pvm.map(([l, v]) => ({ label: l, v: Math.abs(v), s: v })), { fmtv: v => (sgn.get(v) < 0 ? '−' : '+') + gbpK(v), color: r => r.s < 0 ? css('--s2') : css('--s1'), tipf: r => `<b>${r.label}</b><br>${r.s < 0 ? '−' : '+'}${gbp(Math.abs(r.s))}`, labelW: 200 });
    para(c3, 'cap', 'Blue adds revenue, orange removes it. Bars show size. Total change in gross sales: ' + gbp(D.pvm.reduce((a, r) => a + r[1], 0)) + '.');
    const c4 = card(g2, 'Identified vs unidentified net revenue', 'All of the net growth sits in orders with no Customer ID.');
    const yrs = ['FY2010', 'FY2011'];
    legend(c4, [['Identified customers', css('--s1')], ['No Customer ID', css('--s2')]]);
    columns(c4, yrs, [{ name: 'Identified', color: css('--s1'), values: [K.ident10, K.ident11] }, { name: 'No Customer ID', color: css('--s2'), values: [K.net10 - K.ident10, K.net11 - K.ident11] }], { stacked: true, yfmt: v => gbpM(v), h: 240 });
  },
  'Products': root => {
    para(root, 'q', 'Which products carry the business, and which are slipping?');
    tiles(root, [['Active SKUs FY2011', fmt.int(K.skus11), chg(K.skus11, K.skus10)], ['Top 20% of SKUs share', fmt.pct(K.top20sku11), 'of net revenue'], ['Return rate', fmt.pct(K.ret11), pts(K.ret11, K.ret10)], ['New SKUs revenue', gbpM(D.pvm.find(r => r[0].startsWith('New'))[1]), 'from products first sold in FY2011']]);
    const g = grid(root);
    const c1 = card(g, 'Net revenue by product group, FY2011', 'Hover for the change vs FY2010.');
    legend(c1, [['FY2011', css('--s1')], ['FY2010', css('--ctx')]]);
    const pg = D.groups.map(r => r[0]);
    columns(c1, pg.map(s => s.split(' ')[0]), [{ name: 'FY2011', color: css('--s1'), values: D.groups.map(r => r[2]) }, { name: 'FY2010', color: css('--ctx'), values: D.groups.map(r => r[1]) }], { yfmt: gbpK });
    const c2 = card(g, 'Product group growth, FY2011 vs FY2010', '');
    const gr = D.groups.map(r => ({ label: r[0], v: Math.abs(r[2] / r[1] - 1), s: r[2] / r[1] - 1 })).sort((a, b) => b.s - a.s);
    const gs = new Map(gr.map(r => [r.v, r.s]));
    hbars(c2, gr, { fmtv: v => (gs.get(v) < 0 ? '−' : '+') + (v * 100).toFixed(1) + '%', color: r => r.s < 0 ? css('--s2') : css('--s1'), tipf: r => `<b>${r.label}</b><br>${fmt.spct(r.s, 1)}`, labelW: 180 });
    para(c2, 'cap', 'Blue = growth, orange = decline.');
    const c3 = card(root, 'Top 25 products by FY2011 net revenue', 'Click a column to sort. Return rate = returns ÷ gross sales.'); c3.style.marginTop = '12px';
    table(c3, [{ h: 'Stock code', l: 1 }, { h: 'Product', l: 1 }, { h: 'Group', l: 1 }, { h: 'ABC', l: 1 }, { h: 'FY2011', f: gbp }, { h: 'FY2010', f: gbp }, { h: 'YoY', f: v => fmt.spct(v, 1) }, { h: 'Return rate', f: v => fmt.pct(v, 1) }], D.skus.map(r => [...r]), { scroll: true });
  },
  'Markets': root => {
    para(root, 'q', 'Which markets are strong, weak or fragile? Growth figures always sit next to the number of accounts.');
    tiles(root, [['UK share of net revenue', fmt.pct(1 - K.intl11), 'FY2011'], ['International revenue', gbpM(K.net11 * K.intl11), chg(K.net11 * K.intl11, K.net10 * K.intl10)], ['Countries with sales', fmt.int(D.countries.filter(r => r[1] > 0).length), 'FY2011']]);
    const g = grid(root);
    const c1 = card(g, 'Top international markets, FY2011 net revenue', 'Hover for accounts and the largest account\'s share.');
    const intl = D.countries.filter(r => r[0] !== 'United Kingdom').slice(0, 12);
    hbars(c1, intl.map(r => ({ label: r[0], v: r[1], r })), { fmtv: gbpK, color: x => x.r[5] >= 0.5 ? css('--s2') : css('--s1'), tipf: x => `<b>${x.label}</b><br>FY2011 ${gbp(x.r[1])}<br>YoY ${fmt.spct(x.r[3], 1)}<br>${x.r[4]} accounts<br>Largest account: ${fmt.pct(x.r[5], 0)} of revenue` });
    para(c1, 'cap', 'Orange = one account brings in half or more of the market\'s revenue (a key account, not a market).');
    const c2 = card(g, 'Net revenue by region', '');
    legend(c2, [['FY2011', css('--s1')], ['FY2010', css('--ctx')]]);
    columns(c2, D.region_tot.map(r => r[0]), [{ name: 'FY2011', color: css('--s1'), values: D.region_tot.map(r => r[2]) }, { name: 'FY2010', color: css('--ctx'), values: D.region_tot.map(r => r[1]) }], { yfmt: gbpM, h: 240 });
    const c3 = card(root, 'Market scorecard', 'Click a column to sort.'); c3.style.marginTop = '12px';
    table(c3, [{ h: 'Country', l: 1 }, { h: 'FY2011', f: gbp }, { h: 'FY2010', f: gbp }, { h: 'YoY', f: v => fmt.spct(v, 1) }, { h: 'Accounts FY2011', f: fmt.int }, { h: 'Largest account share', f: v => fmt.pct(v, 0) }, { h: 'Region', l: 1 }], D.countries.map(r => [...r]), { scroll: true });
  },
  'Customers': root => {
    para(root, 'q', 'How do customers buy, are we keeping them, and who is slipping away?');
    tiles(root, [['Active customers FY2011', fmt.int(K.cust11), chg(K.cust11, K.cust10)], ['Repeat customer rate', fmt.pct(K.rep11), pts(K.rep11, K.rep10)], ['Revenue per customer', gbp(K.rpc11), chg(K.rpc11, K.rpc10)], ['Top 10 customers share', fmt.pct(K.top10_11), 'of identified revenue'], ['Quiet in peak season', fmt.int(D.quiet_n), 'accounts, ' + gbpK(D.quiet_value) + ' spent Jun–Aug 2011']]);
    const g = grid(root);
    const c1 = card(g, 'Customer segments (all identified customers)', 'Hover for lifetime revenue.');
    hbars(c1, D.segments.map(r => ({ label: r[0], v: r[1], rev: r[2] })), { fmtv: fmt.int, color: r => r.label.startsWith('At Risk') ? css('--s2') : css('--s1'), tipf: r => `<b>${r.label}</b><br>${fmt.int(r.v)} customers<br>Lifetime net revenue ${gbp(r.rev)}` });
    const c2 = card(g, 'Share of FY2011 identified revenue by orders per customer', 'Customers with 10+ orders are a small group but bring half the revenue.');
    legend(c2, [['Share of customers', css('--ctx')], ['Share of revenue', css('--s1')]]);
    columns(c2, D.freq.map(r => r[0]), [{ name: 'Share of customers', color: css('--ctx'), values: D.freq.map(r => r[1]) }, { name: 'Share of revenue', color: css('--s1'), values: D.freq.map(r => r[2]) }], { yfmt: v => fmt.pct(v, 0), h: 240 });
    const c3 = card(root, 'Win-back list: accounts that ordered in Jun–Aug 2011 but not in Sep–Nov 2011', 'Top 30 by lifetime net revenue. Click a column to sort.'); c3.style.marginTop = '12px';
    table(c3, [{ h: 'Customer ID', l: 1 }, { h: 'Country', l: 1 }, { h: 'Lifetime orders', f: fmt.int }, { h: 'Lifetime net revenue', f: gbp }, { h: 'Jun–Aug 2011 spend', f: gbp }, { h: 'Last order', l: 1 }], D.quiet.map(r => [...r]), { scroll: true });
  },
  'Insights & Actions': root => {
    para(root, 'q', 'What should management do next? Ranked by strength of evidence.');
    D.findings.forEach(([t, b]) => para(root, 'note', `<b>${t}</b>${b}`));
    const c = card(root, 'Opportunities', ''); c.style.marginBottom = '12px';
    table(c, [{ h: '#' }, { h: 'Opportunity', l: 1 }, { h: 'Evidence', l: 1 }, { h: 'Size indicator', l: 1 }], D.opps.map(r => [...r]), { sortable: false });
    para(root, 'note', '<b>What this analysis cannot tell you</b>Profitability (no cost data), market share (no market totals), why customers changed behaviour (no CRM or survey data), or promotion effects (no promotion flags).');
  }
};

const tabs = $('#tabs'); const main = $('#main');
const slug = n => n.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
function go(name) {
  [...tabs.children].forEach(b => b.setAttribute('aria-selected', b.textContent === name));
  main.innerHTML = ''; PAGES[name](main); try { history.replaceState(null, '', '#' + slug(name)); } catch (e) {}
}
Object.keys(PAGES).forEach(n => { const b = document.createElement('button'); b.textContent = n; b.setAttribute('role', 'tab'); b.onclick = () => go(n); tabs.appendChild(b); });
const fromHash = () => Object.keys(PAGES).find(n => slug(n) === location.hash.slice(1)) || 'Overview';
go(fromHash()); addEventListener('hashchange', () => go(fromHash()));
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => go([...tabs.children].find(b => b.getAttribute('aria-selected') === 'true').textContent));
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
