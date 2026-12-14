// Executive presentation for the Commercial Performance Intelligence project.
// All numbers come from reports/figures/figure_data.json and reports/kpi_reference.csv (computed from the data).
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const ROOT = process.argv[2];
const OUT = process.argv[3];
const D = JSON.parse(fs.readFileSync(ROOT + "/reports/figures/figure_data.json", "utf8"));

const THEME = {
  name: "Commercial Review",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "191919", lt1: "FFFFFF", dk2: "1F2A44", lt2: "F3F5F8",
    accent1: "257DE0", accent2: "F47230", accent3: "9AA5B1", accent4: "00B894",
    accent5: "6A4CE2", accent6: "F2A600", hlink: "257DE0", folHlink: "6A4CE2",
  },
};
const HEX = { navy: "1F2A44", blue: "257DE0", orange: "F47230", grey: "9AA5B1", text: "191919", sub: "5F6670", rule: "E3E6EA", tint: "F3F5F8" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Commercial Performance Review FY2011";
pres.author = "Uttam";
const C = pres.SchemeColor;

const SRC = "Source: UCI Online Retail II (Chen, 2012, CC BY 4.0), cleaned. Product lines, net of returns, GBP. Revenue, not profit.";

pres.defineSlideMaster({
  title: "DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 2.3, w: 11.9, h: 1.4, fontSize: 40, bold: true, color: C.background1, valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.9, w: 11.9, h: 1.6, fontSize: 18, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 28, bold: true, color: C.text2, valign: "top", align: "left" }, text: "" } },
    { text: { text: SRC, options: { x: 0.6, y: 7.0, w: 10.5, h: 0.3, fontSize: 9, color: "5F6670", fontFace: "Calibri" } } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 9, color: "5F6670" },
});

const pct = (v, d = 1) => (v >= 0 ? "+" : "") + (v * 100).toFixed(d) + "%";
const gbpm = (v) => "£" + (v / 1e6).toFixed(2) + "m";
const axisFont = { catAxisLabelColor: HEX.sub, valAxisLabelColor: HEX.sub, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11,
  dataLabelColor: HEX.text, legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.sub };

function text(slide, t, o) { slide.addText(t, Object.assign({ isTextBox: true, fontSize: 14, color: C.text1, valign: "top", margin: 0 }, o)); }
function card(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.08, objectName: name });
}
function stat(slide, x, y, w, big, label, color, name) {
  card(slide, x, y, w, 1.75, name);
  text(slide, big, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: 0.8, fontSize: 40, bold: true, color: color, fontFace: "Cambria" });
  text(slide, label, { x: x + 0.25, y: y + 1.05, w: w - 0.5, h: 0.6, fontSize: 13, color: C.text1 });
}
function bullets(slide, items, o) {
  slide.addText(items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < items.length - 1 } })),
    Object.assign({ isTextBox: true, fontSize: 15, color: C.text1, valign: "top", paraSpaceAfter: 8, margin: 0 }, o));
}
function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}

// ---------------------------------------------------------------------- 1. Title
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Opening" });
s.addText("Commercial Performance Review FY2011", { placeholder: "title" });
s.addText([
  { text: "Growth drivers, concentration risks and where to act next", options: { breakLine: true } },
  { text: "Portfolio project by Uttam  |  Online giftware wholesaler data (UCI Online Retail II), not Nestlé data", options: { fontSize: 13 } },
], { placeholder: "body" });

// ---------------------------------------------------------------------- 2. Executive summary
const y = D.drivers.yoy;
s = content("Revenue grew 1.5%, but volume fell and all growth is unattributed", "Opening");
stat(s, 0.6, 1.45, 3.85, pct(y["Net revenue"]), "Net revenue FY2011 vs FY2010 (£9.29m)", C.accent1, "stat-net");
stat(s, 4.74, 1.45, 3.85, pct(y["Units sold"]), "Units sold: growth came from mix, not volume", C.accent2, "stat-units");
stat(s, 8.88, 1.45, 3.85, pct(y["Identified net revenue"]), "Revenue from identified customers", C.accent2, "stat-ident");
bullets(s, [
  "New products added £1.97m; continuing products lost £1.00m on volume and £0.15m on price.",
  "Unidentified revenue (no Customer ID) grew 32% to 15.1% of the total. Customer KPIs need a data fix first.",
  "Concentration: UK 84%, Sep-Nov 38% of the year, top 1% of accounts 30% of identified revenue.",
  "International +14%, but Netherlands, Ireland and Australia are each one or two accounts.",
  "620 accounts that ordered in Jun-Aug 2011 placed nothing in the Sep-Nov peak: a ready call list.",
], { x: 0.6, y: 3.55, w: 12.1, h: 3.2 });
s.addNotes("Lead with the headline: growth is thin and not volume-driven. Then the three risks: unattributed revenue, concentration, quiet accounts.");

// ---------------------------------------------------------------------- 3. Problem & approach
s = content("One trusted view of commercial performance, built in four steps", "Opening");
text(s, "The problem: revenue figures from different teams never matched. Cancellations, duplicates and fees were treated differently, and nobody could say what drove growth.",
  { x: 0.6, y: 1.35, w: 12.1, h: 0.8, fontSize: 16 });
const steps = [
  ["1  Clean & reconcile", "Python pipeline, 17 data issues logged. 1.07m raw rows to 1.03m clean, reconciled to the penny."],
  ["2  Model", "Star schema: one sales fact, four dimensions, Dec-Nov fiscal calendar."],
  ["3  Analyse", "15 SQL queries (CTEs, window functions). Results cross-checked in Python."],
  ["4  Dashboard", "Power BI: 4 pages, 39 DAX measures with written definitions."],
];
steps.forEach(([h, b], i) => {
  const x = 0.6 + i * 3.08;
  card(s, x, 2.45, 2.9, 2.6, "step-" + i);
  text(s, h, { x: x + 0.2, y: 2.65, w: 2.5, h: 0.5, fontSize: 17, bold: true, color: C.text2, fontFace: "Cambria" });
  text(s, b, { x: x + 0.2, y: 3.25, w: 2.5, h: 1.7, fontSize: 14 });
});
text(s, "Stakeholders served: Commercial Director, Finance, Category, Market and Key Account managers, Supply planning.",
  { x: 0.6, y: 5.45, w: 12.1, h: 0.5, fontSize: 14, color: "5F6670" });

// ---------------------------------------------------------------------- 4. Growth drivers
pres.addSection({ title: "Findings" });
s = content("Bigger, pricier orders offset fewer units and orders", "Findings");
const dk = ["Net revenue", "Active customers", "Orders per customer", "Average order value", "Units sold", "Average selling price"];
s.addChart(pres.charts.BAR, [{ name: "YoY change", labels: dk, values: dk.map((k) => +(y[k] * 100).toFixed(1)) }], {
  x: 0.6, y: 1.35, w: 7.4, h: 5.4, barDir: "bar", chartColors: dk.map((k) => (y[k] >= 0 ? HEX.blue : HEX.orange)),
  invertedColors: [HEX.orange], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '+0.0"%";-0.0"%"',
  valAxisLabelFormatCode: '0"%"', valGridLine: { color: HEX.rule, size: 0.5 }, catGridLine: { style: "none" },
  catAxisOrientation: "maxMin", catAxisLabelPos: "low", showLegend: false, showTitle: true, title: "FY2011 vs FY2010, % change", titleFontSize: 13,
  titleColor: HEX.text, titleFontFace: "+mn-lt", ...axisFont,
});
bullets(s, [
  "Average selling price rose 10%, but continuing products were not repriced upward (price effect -£0.15m).",
  "The rise is mix: 651 new SKUs sold at higher prices and added £1.97m.",
  "Continuing products lost £1.00m of volume. The core range is shrinking.",
  "Implication: growth depends on a constant flow of successful new products.",
], { x: 8.3, y: 1.6, w: 4.4, h: 5.0, fontSize: 15 });

// ---------------------------------------------------------------------- 5. Bridge
const b = D.bridge;
s = content("New products added £1.97m; the existing range lost £1.15m", "Findings");
const bl = ["FY2010", "Volume", "Price", "New SKUs", "Discontinued", "FY2011"];
let run = b.start; const base = [], up = [], down = [], tot = [];
[["t", b.start], ["d", b.volume], ["d", b.price], ["d", b.new_skus], ["d", b.discontinued], ["t", b.end]].forEach(([k, v]) => {
  if (k === "t") { base.push(0); up.push(0); down.push(0); tot.push(v / 1e6); run = v; }
  else { const lo = v >= 0 ? run : run + v; base.push(lo / 1e6); up.push(v >= 0 ? v / 1e6 : 0); down.push(v < 0 ? -v / 1e6 : 0); tot.push(0); run += v; }
});
s.addChart(pres.charts.BAR, [
  { name: "base", labels: bl, values: base }, { name: "Total", labels: bl, values: tot },
  { name: "Increase", labels: bl, values: up }, { name: "Decrease", labels: bl, values: down },
], {
  x: 0.6, y: 1.35, w: 8.0, h: 5.4, barDir: "col", barGrouping: "stacked", chartColors: ["FFFFFF", HEX.grey, HEX.blue, HEX.orange],
  valAxisMinVal: 6, valAxisMaxVal: 11, valAxisLabelFormatCode: '"£"0.0"m"', valGridLine: { color: HEX.rule, size: 0.5 },
  catGridLine: { style: "none" }, showLegend: false, showTitle: true, title: "Gross sales bridge, £m (axis starts at £6m)",
  titleFontSize: 13, titleColor: HEX.text, titleFontFace: "+mn-lt", ...axisFont,
});
const lab = [["FY2010", gbpm(b.start)], ["Volume", "-" + gbpm(-b.volume)], ["Price", "-" + gbpm(-b.price)], ["New SKUs", "+" + gbpm(b.new_skus)], ["Discontinued", "-" + gbpm(-b.discontinued)], ["FY2011", gbpm(b.end)]];
s.addTable([[{ text: "Step", options: { bold: true } }, { text: "£", options: { bold: true, align: "right" } }]].concat(lab.map(([a, v]) => [a, { text: v, options: { align: "right" } }])), {
  x: 8.9, y: 1.6, w: 3.8, colW: [2.2, 1.6], fontSize: 13, fontFace: "Calibri", color: HEX.text, border: { type: "solid", color: HEX.rule, pt: 0.75 }, rowH: 0.38,
});
text(s, "Continuing SKUs = sold in both years. Some 'new' SKUs may be re-coded old ones, which would shift value from volume to new range.",
  { x: 8.9, y: 4.6, w: 3.8, h: 1.5, fontSize: 12, color: "5F6670" });

// ---------------------------------------------------------------------- 6. Unidentified revenue
const d10 = D.drivers.fy2010, d11 = D.drivers.fy2011;
s = content("Without unattributed revenue, the business shrank 2.5%", "Findings");
s.addChart(pres.charts.BAR, [
  { name: "FY2010", labels: ["Identified customers", "No Customer ID"], values: [d10["Identified net revenue"] / 1e6, d10["Unidentified net revenue"] / 1e6] },
  { name: "FY2011", labels: ["Identified customers", "No Customer ID"], values: [d11["Identified net revenue"] / 1e6, d11["Unidentified net revenue"] / 1e6] },
], {
  x: 0.6, y: 1.35, w: 6.6, h: 5.4, barDir: "col", barGapWidthPct: 60, chartColors: [HEX.grey, HEX.blue], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: '"£"0.00"m"', valAxisLabelFormatCode: '"£"0"m"', valGridLine: { color: HEX.rule, size: 0.5 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "t", showTitle: true, title: "Net revenue, £m", titleFontSize: 13, titleColor: HEX.text, titleFontFace: "+mn-lt", ...axisFont,
});
stat(s, 7.6, 1.45, 5.1, pct(y["Unidentified net revenue"], 0), "Unidentified revenue growth: now 15.1% of net revenue (11.6% last year)", C.accent1, "stat-unid");
bullets(s, [
  "Either a real new channel (guest or consumer orders), or existing accounts ordering without their ID being captured.",
  "The data cannot tell which. Retention and revenue-per-customer KPIs may be understated.",
  "Action: fix ID capture for trade orders; keep 'Unidentified Revenue %' on the executive page.",
], { x: 7.6, y: 3.5, w: 5.1, h: 3.2, fontSize: 14 });

// ---------------------------------------------------------------------- 7. Seasonality
const months = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"];
s = content("September to November delivers 38% of the year's revenue", "Findings");
s.addChart(pres.charts.LINE, [
  { name: "FY2010", labels: months, values: D.monthly.fy2010.map((v) => v / 1e3) },
  { name: "FY2011", labels: months, values: D.monthly.fy2011.map((v) => v / 1e3) },
], {
  x: 0.6, y: 1.35, w: 8.2, h: 5.4, chartColors: [HEX.grey, HEX.blue], lineSize: 2, lineDataSymbolSize: 6,
  valAxisLabelFormatCode: '"£"#,##0"k"', valGridLine: { color: HEX.rule, size: 0.5 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "t", showTitle: true, title: "Net revenue by fiscal month, £k", titleFontSize: 13, titleColor: HEX.text, titleFontFace: "+mn-lt", ...axisFont,
});
bullets(s, [
  "November alone: £1.43m, three times April.",
  "A stock-out or lost account in autumn costs more than in any other quarter.",
  "Flat monthly targets would show meaningless 'misses' from January to August.",
  "Action: seasonal targets; commit A-item stock before September; account reviews in July-August.",
], { x: 9.1, y: 1.6, w: 3.6, h: 5.0, fontSize: 14 });

// ---------------------------------------------------------------------- 8. Markets
s = content("International grew 14%, but three markets are single accounts", "Findings");
const mk = D.markets.filter((r) => r.country !== "United Kingdom").slice(0, 7);
s.addTable([
  ["Market", "FY2011", "YoY", "Accounts", "Top account share"].map((t) => ({ text: t, options: { bold: true, fill: { color: HEX.tint } } })),
  ["Netherlands", "£272k", "+3.5%", "9", { text: "98%", options: { bold: true, color: HEX.orange } }],
  ["Ireland", "£252k", { text: "-26.6%", options: { color: HEX.orange } }, "3", { text: "93% (top 2)", options: { bold: true, color: HEX.orange } }],
  ["Germany", "£194k", "+11.4%", "93", "7%"],
  ["France", "£176k", { text: "+57.8%", options: { color: HEX.blue, bold: true } }, "86", "11%"],
  ["Australia", "£137k", "+366%", "9", { text: "90%", options: { bold: true, color: HEX.orange } }],
], { x: 0.6, y: 1.45, w: 7.6, colW: [1.9, 1.3, 1.3, 1.3, 1.8], fontSize: 14, fontFace: "Calibri", color: HEX.text, border: { type: "solid", color: HEX.rule, pt: 0.75 }, rowH: 0.5 });
stat(s, 8.6, 1.45, 4.1, "84%", "of net revenue is UK, flat at -0.6% vs last year", C.accent2, "stat-uk");
bullets(s, [
  "'Australia +366%' is one customer, not a market trend.",
  "France and Germany grew through many accounts (France 43 to 86).",
  "Action: manage NL, IE, AU as key accounts; invest market development in France and Germany.",
], { x: 8.6, y: 3.5, w: 4.1, h: 3.2, fontSize: 14 });
text(s, "Account counts and shares: identified customers, FY2011. Country = invoice country.", { x: 0.6, y: 4.75, w: 7.6, h: 0.4, fontSize: 12, color: "5F6670" });

// ---------------------------------------------------------------------- 9. Customers
const fb = D.frequency_bands;
s = content("8% of accounts make 52% of revenue; 620 went quiet at peak", "Findings");
const bands = ["1 order", "2-3 orders", "4-9 orders", "10+ orders"];
s.addChart(pres.charts.BAR, [
  { name: "% of customers", labels: bands, values: bands.map((k) => +(fb.customers[k] * 100).toFixed(1)) },
  { name: "% of identified revenue", labels: bands, values: bands.map((k) => +(fb.revenue[k] * 100).toFixed(1)) },
], {
  x: 0.6, y: 1.35, w: 7.2, h: 5.4, barDir: "col", chartColors: [HEX.grey, HEX.blue], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: '0"%"', valAxisLabelFormatCode: '0"%"', valAxisMaxVal: 60, valGridLine: { color: HEX.rule, size: 0.5 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "t", showTitle: true, title: "FY2011 customers by number of orders", titleFontSize: 13, titleColor: HEX.text, titleFontFace: "+mn-lt", ...axisFont,
});
stat(s, 8.2, 1.45, 4.5, "620", "accounts ordered in Jun-Aug 2011 (£262k) but not in the Sep-Nov peak", C.accent2, "stat-quiet");
bullets(s, [
  "Top 1% of accounts (43) = 30% of identified revenue.",
  "36% of customers bought once and gave 7% of revenue.",
  "63.9% of FY2010 customers came back in FY2011.",
], { x: 8.2, y: 3.5, w: 4.5, h: 3.2, fontSize: 14 });

// ---------------------------------------------------------------------- 10. Recommendations
pres.addSection({ title: "Actions" });
s = content("Six actions, ranked by strength of evidence", "Actions");
const rec = [
  ["Action", "Owner", "KPI to track"],
  ["Call the 620 accounts that missed the peak, largest first", "Sales", "Win-back rate, £ recovered"],
  ["Key-account programme for the top 50 accounts", "Key Account Mgmt", "Top 10 Customer Share %, account YoY"],
  ["Make Customer ID mandatory on trade orders", "Data / IT", "Unidentified Revenue % below 10%"],
  ["Market development in France and Germany", "Market Managers", "Active accounts per market"],
  ["Second-order programme for first-time buyers", "Marketing", "Repeat Customer Rate %"],
  ["Manage new-product revenue as a KPI; review A-items losing volume", "Category", "Revenue from SKUs < 12 months old"],
];
s.addTable(rec.map((r, i) => r.map((t) => ({ text: t, options: i === 0 ? { bold: true, fill: { color: HEX.tint } } : {} }))), {
  x: 0.6, y: 1.45, w: 12.1, colW: [6.3, 2.4, 3.4], fontSize: 14, fontFace: "Calibri", color: HEX.text, border: { type: "solid", color: HEX.rule, pt: 0.75 }, rowH: 0.62,
});

// ---------------------------------------------------------------------- 11. Limitations & next steps
s = content("What this analysis cannot tell us, and what comes next", "Actions");
card(s, 0.6, 1.45, 5.9, 4.0, "limits");
text(s, "Limitations", { x: 0.85, y: 1.65, w: 5.4, h: 0.5, fontSize: 20, bold: true, color: C.text2, fontFace: "Cambria" });
bullets(s, [
  "Revenue only: no costs, so no margin or profitability.",
  "No market totals, so no market share.",
  "15% of revenue has no customer, so customer KPIs are partial.",
  "No CRM or promotion data: we see what changed, not why.",
  "Returns are booked when they happen, not against the original order.",
], { x: 0.85, y: 2.3, w: 5.4, h: 3.0, fontSize: 15 });
card(s, 6.8, 1.45, 5.9, 4.0, "next");
text(s, "Next steps", { x: 7.05, y: 1.65, w: 5.4, h: 0.5, fontSize: 20, bold: true, color: C.text2, fontFace: "Cambria" });
bullets(s, [
  "Add cost of goods to move from revenue to gross margin.",
  "Add targets (operating plan) to report vs plan, not only vs last year.",
  "Resolve the Customer ID gap, then re-run retention KPIs.",
  "Automate refresh: scheduled pipeline + Power BI service.",
  "Build a monthly business-review pack from the dashboard.",
], { x: 7.05, y: 2.3, w: 5.4, h: 3.0, fontSize: 15 });

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
