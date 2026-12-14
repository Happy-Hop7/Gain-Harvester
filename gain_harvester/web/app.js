"use strict";

/* ------------------------------------------------------------------ state + helpers */
const S = {
  strings: {}, langs: {}, lang: "de", settings: {}, year: new Date().getFullYear(),
  manual: {},          // ISIN -> shares chosen by hand
  used: null,          // manual override of "already used"; null = from export
  data: null,          // last /api/plan response
  expanded: new Set(), // ISINs with open lot table
  loaded: false,
};
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function t(key, vars = {}) {
  let s = (S.strings[S.lang] || {})[key];
  if (s === undefined) s = key;
  for (const [k, v] of Object.entries(vars)) s = s.split("{" + k + "}").join(v);
  return s;
}
const locale = () => (S.lang === "de" ? "de-DE" : "en-US");
function num(x, d = 2) {
  if (x === null || x === undefined || Number.isNaN(x)) return "–";
  return new Intl.NumberFormat(locale(), { minimumFractionDigits: d, maximumFractionDigits: d }).format(x);
}
const eur = (x, d = 2) => (x === null || x === undefined ? "–" : num(x, d) + " €");
const signed = (x, d = 2) => (x === null || x === undefined ? "–" : (x > 0 ? "+" : "") + num(x, d));
function fdate(iso) {
  if (!iso || iso.length < 10) return iso || "";
  return S.lang === "de" ? `${iso.slice(8, 10)}.${iso.slice(5, 7)}.${iso.slice(0, 4)}` : iso.slice(0, 10);
}
function fstamp(iso) {
  if (!iso || iso.length < 16) return iso || "";
  const day = S.lang === "de" ? `${iso.slice(8, 10)}.${iso.slice(5, 7)}.` : iso.slice(5, 10);
  return `${day} ${iso.slice(11, 16)}`;
}
function parseNum(v) {
  let s = String(v ?? "").trim().replace(/\s|€|%/g, "");
  if (s === "") return NaN;
  if (S.lang === "en") {
    s = s.replace(/,/g, "");                                                 // 1,234.56
  } else if (s.includes(",")) {
    s = s.replace(/\./g, "").replace(",", ".");                              // 1.234,56
  } else if (/^-?\d{1,3}(\.\d{3})+$/.test(s)) {
    s = s.replace(/\./g, "");                                                // 2.000 = two thousand
  }
  return parseFloat(s);
}
function kindLabel(ac) { return t("kind_" + ac); }
function sourceLabel(src) {
  const m = { manual: "src_manual", "Tradegate last": "src_tradegate_last", "Tradegate bid/ask": "src_tradegate_mid",
    "Tradegate bid": "src_tradegate_bid", file: "src_file" };
  return m[src] ? t(m[src]) : src;
}

const BOOT = window.__BOOT__ || {};   // first answers embedded by the server
const PARAMS = new URLSearchParams(location.search);

async function api(path, body, opts = {}) {
  if (BOOT[path]) { const v = BOOT[path]; delete BOOT[path]; return v; }
  const init = body === undefined ? {} : {
    method: "POST",
    headers: opts.headers || { "Content-Type": "application/json" },
    body: opts.raw ? body : JSON.stringify(body),
  };
  const r = await fetch(path, init);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

let toastTimer;
function toast(msg, ms = 3200) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), ms);
}

function debounce(fn, ms) {
  let id;
  return (...a) => { clearTimeout(id); id = setTimeout(() => fn(...a), ms); };
}

/* ------------------------------------------------------------------ init */
async function init() {
  const j = await api("/api/init");
  S.strings = j.strings; S.langs = j.langs; S.settings = j.settings; S.year = j.year;
  S.lang = PARAMS.get("lang") || j.settings.lang || "de";
  S.pieBasis = PARAMS.get("pie") || localStorage.getItem("pieBasis") || "proceeds";
  // ?mode=, ?withdraw=, ?gain=, ?church= are applied by the server before the page is sent
  (PARAMS.get("expand") || "").split(",").filter(Boolean).forEach((i) => S.expanded.add(i));
  bindStatic();
  applyLang();
  fillControls();
  if (j.loaded) {
    S.loaded = true;
    showApp();
    await recalc();
    autoRefresh();
  } else {
    showEmpty(false);
    if (j.settings.csv) $("#pathInput").value = j.settings.csv;
  }
}

function applyLang() {
  document.documentElement.lang = S.lang;
  document.title = "Gain Harvester – " + t("app_subtitle");
  $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  $$("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  $$("#langSeg button").forEach((b) => b.classList.toggle("on", b.dataset.lang === S.lang));
  $("#themeBtn").title = t("theme");
}

function fillControls() {
  const s = S.settings;
  $("#allowance").value = num(s.allowance, 0);
  $("#gain").value = num(s.gain, 0);
  $("#withdraw").value = num(s.withdraw ?? 5000, 0);
  $("#tfs").value = num(s.tfs, 0);
  $("#fee").value = num(s.fee, 2);
  $("#church").value = String(s.church ?? 0);
  $("#year").value = S.year;
  setMode(s.mode || "allowance", false);
}

function setMode(mode, run = true) {
  S.settings.mode = mode;
  $$("#modeSeg button").forEach((b) => b.classList.toggle("on", b.dataset.mode === mode));
  $$("[data-show]").forEach((el) => el.classList.toggle("hidden", !el.dataset.show.split(" ").includes(mode)));
  const hint = { allowance: "hint_allowance", gain: "hint_gain", withdraw: "hint_withdraw" }[mode];
  $("#modeHint").textContent = hint ? t(hint) : "";
  if (run) recalcSoon();
}

function showEmpty(canGoBack) {
  $("#empty").classList.remove("hidden");
  $("#app").classList.add("hidden");
  $("#backBtn").classList.toggle("hidden", !canGoBack);
}
function showApp() {
  $("#empty").classList.add("hidden");
  $("#app").classList.remove("hidden");
}

/* ------------------------------------------------------------------ static bindings */
function bindStatic() {
  $$("#langSeg button").forEach((b) => b.addEventListener("click", () => {
    S.lang = b.dataset.lang;
    S.settings.lang = S.lang;
    applyLang();
    fillControls();
    $("#positions").innerHTML = "";
    if (S.loaded) recalc(); else api("/api/plan", { lang: S.lang }).catch(() => {});
  }));
  $("#themeBtn").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("theme", next);
  });
  $$("#modeSeg button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));

  const onNum = (key) => (e) => {
    const v = parseNum(e.target.value);
    if (!Number.isNaN(v)) { S.settings[key] = v; recalcSoon(); }
  };
  $("#allowance").addEventListener("input", onNum("allowance"));
  $("#gain").addEventListener("input", onNum("gain"));
  $("#withdraw").addEventListener("input", onNum("withdraw"));
  $("#tfs").addEventListener("input", onNum("tfs"));
  $("#fee").addEventListener("input", onNum("fee"));
  $("#church").addEventListener("change", (e) => { S.settings.church = parseFloat(e.target.value); recalc(); });
  $$("#pieSeg button").forEach((b) => b.addEventListener("click", () => {
    S.pieBasis = b.dataset.basis;
    localStorage.setItem("pieBasis", S.pieBasis);
    if (S.data) renderPie(S.data);
  }));
  $("#used").addEventListener("input", (e) => {
    const v = parseNum(e.target.value);
    S.used = Number.isNaN(v) ? null : v;
    recalcSoon();
  });
  $("#usedAuto").addEventListener("click", () => { S.used = null; recalc(); });
  $("#year").addEventListener("input", (e) => {
    const v = parseInt(e.target.value, 10);
    if (v > 1990 && v < 2200) { S.year = v; S.used = null; recalcSoon(); }
  });
  $("#resetManual").addEventListener("click", () => { S.manual = {}; recalc(); });

  $("#refreshBtn").addEventListener("click", () => refreshPrices());
  $("#fileChip").addEventListener("click", () => showEmpty(true));
  $("#backBtn").addEventListener("click", showApp);

  // file upload / drag & drop
  const drop = $("#drop");
  $("#fileInput").addEventListener("change", (e) => e.target.files[0] && uploadFile(e.target.files[0]));
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => e.dataTransfer.files[0] && uploadFile(e.dataTransfer.files[0]));
  $("#pathLoad").addEventListener("click", loadPath);
  $("#pathInput").addEventListener("keydown", (e) => e.key === "Enter" && loadPath());
}

async function uploadFile(file) {
  try {
    const text = await file.text();
    await api("/api/upload", text, { raw: true, headers: { "Content-Type": "text/csv", "X-Filename": encodeURIComponent(file.name) } });
    afterLoad();
  } catch (e) { toast(t("load_error") + ": " + e.message, 6000); }
}
async function loadPath() {
  try {
    await api("/api/load", { path: $("#pathInput").value });
    afterLoad();
  } catch (e) { toast(t("load_error") + ": " + e.message, 6000); }
}
async function afterLoad() {
  S.loaded = true; S.manual = {}; S.used = null; S.expanded.clear();
  $("#positions").innerHTML = "";
  showApp();
  await recalc();
  autoRefresh();
}

/* ------------------------------------------------------------------ server calls */
let planSeq = 0;
async function recalc() {
  if (!S.loaded) return;
  const seq = ++planSeq;
  const s = S.settings;
  const body = {
    lang: S.lang, mode: s.mode, allowance: s.allowance, gain: s.gain, withdraw: s.withdraw, tfs: s.tfs, fee: s.fee, church: s.church ?? 0,
    excluded: s.excluded || [], manual: S.manual, used: S.used, year: S.year,
  };
  try {
    const d = await api("/api/plan", body);
    if (seq !== planSeq) return; // a newer request is on its way
    if (!d.loaded) { S.loaded = false; showEmpty(false); return; }
    S.data = d;
    render();
  } catch (e) { toast(e.message, 6000); }
}
const recalcSoon = debounce(recalc, 160);

async function refreshPrices(isins) {
  const btn = $("#refreshBtn");
  if (btn.disabled) return;
  btn.disabled = true; btn.classList.add("busy");
  toast(t("refreshing"), 20000);
  try {
    const r = await api("/api/prices/refresh", { isins: isins || null });
    const time = new Date().toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit" });
    toast(t("prices_updated", { time }) + (r.failed.length ? t("no_quote_for", { names: r.failed.join(", ") }) : ""),
      r.failed.length ? 8000 : 3000);
    await recalc();
  } catch (e) { toast(e.message, 6000); }
  btn.disabled = false; btn.classList.remove("busy");
}
function autoRefresh() {
  if (S.data && S.data.stale && S.data.stale.length) refreshPrices(S.data.stale);
}

/* ------------------------------------------------------------------ rendering */
function render() {
  const d = S.data;
  $("#fileChip").classList.remove("hidden");
  $("#fileName").textContent = d.source;
  $("#fileChip").title = t("change_file");

  // used field
  const usedInput = $("#used");
  if (document.activeElement !== usedInput) usedInput.value = num(d.used, 2);
  $("#usedAuto").classList.toggle("hidden", S.used === null);
  const ys = d.yearSummary;
  $("#usedBreakdown").textContent = S.settings.mode !== "gain" ? t("used_hint", {
    year: d.year, total: num(ys.total), stock: num(ys.stock), fund: num(ys.fund), div: num(ys.dividends), int: num(ys.interest),
  }) : "";

  computeAlloc(d);
  renderMeter(d);
  renderCalc(d);
  renderPie(d);
  renderOrders(d);
  renderPositions(d);
}

/* How much of the remaining allowance each sale uses; the rest is taxed (estimate). */
function computeAlloc(d) {
  const sells = d.positions.filter((p) => p.sale && p.sale.shares > 1e-9)
    .sort((a, b) => b.sale.taxable - a.sale.taxable);
  let left = d.allowanceLeft;
  const per = {};
  for (const p of sells) {
    const fromAllowance = Math.min(Math.max(p.sale.taxable, 0), left);
    left -= fromAllowance;
    const excess = Math.max(p.sale.taxable - fromAllowance, 0);
    per[p.isin] = { fromAllowance, excess, tax: excess * d.taxRate };
  }
  const sum = (k, f = () => true) => sells.filter(f).reduce((a, p) => a + p.sale[k], 0);
  // losses from single stocks may only be offset against gains from single stocks (Aktienverlusttopf)
  const stock = sum("taxable", (p) => p.assetClass === "STOCK");
  const other = sum("taxable", (p) => p.assetClass !== "STOCK");
  const stockLossCarried = Math.max(-stock, 0);
  const taxable = other + Math.max(stock, 0);
  const fromAllowance = Math.min(Math.max(taxable, 0), d.allowanceLeft);
  const excess = Math.max(taxable - d.allowanceLeft, 0);
  const tax = excess * d.taxRate;
  const P = d.taxParts;
  S.alloc = {
    sells, per, proceeds: sum("proceeds"), cost: sum("cost"), fees: sum("fee"), gain: sum("gain"), taxable,
    exempt: sum("gain") - (stock + other), stockLossCarried, fromAllowance, excess, tax,
    kapest: excess * P.kapest, soli: excess * P.soli, church: excess * P.church,
    net: sum("proceeds") - sum("fee") - tax,
  };
}

function renderMeter(d) {
  const meter = $("#meter");
  const short = d.short > 0.05;
  meter.classList.toggle("short", short);
  let total, used, plan, legend;
  if (S.settings.mode === "allowance") {
    const allowance = Math.max(S.settings.allowance || 0, 0.01);
    used = Math.min(Math.max(d.used, 0), allowance);
    plan = Math.min(d.realised, allowance - used);
    total = allowance;
    const free = Math.max(allowance - used - d.realised, 0);
    $("#meterTitle").textContent = t("meter_allowance_title", { year: d.year });
    $("#meterValue").textContent = eur(used + d.realised, 0) + " / " + eur(allowance, 0);
    legend = `<span><i class="l-used"></i>${t("legend_used")} <b>${eur(used)}</b></span>
      <span><i class="l-plan"></i>${t("legend_plan")} <b>${eur(d.realised)}</b></span>
      <span><i class="l-free"></i>${t("legend_free")} <b>${eur(free)}</b></span>`;
  } else if (S.settings.mode === "withdraw") {
    const A = S.alloc;
    total = Math.max(d.target, 0.01);
    used = 0;
    plan = Math.min(Math.max(A.net, 0), total);
    $("#meterTitle").textContent = t("meter_withdraw_title");
    $("#meterValue").textContent = eur(A.net, 0) + " / " + eur(d.target, 0);
    legend = `<span><i class="l-plan"></i>${t("legend_net")} <b>${eur(A.net)}</b></span>
      <span><i class="l-used"></i>${t("legend_costs")} <b>${eur(A.fees + A.tax)}</b></span>
      <span><i class="l-free"></i>${t("legend_target")} <b>${eur(d.target)}</b></span>`;
  } else {
    total = Math.max(d.target, 0.01);
    used = 0;
    plan = Math.min(d.realised, total);
    $("#meterTitle").textContent = t("meter_gain_title");
    $("#meterValue").textContent = eur(d.realised, 0) + " / " + eur(d.target, 0);
    legend = `<span><i class="l-plan"></i>${t("legend_plan")} <b>${eur(d.realised)}</b></span>
      <span><i class="l-free"></i>${t("legend_target")} <b>${eur(d.target)}</b></span>`;
  }
  $(".m-used", meter).style.width = (used / total) * 100 + "%";
  $(".m-plan", meter).style.width = (plan / total) * 100 + "%";
  $("#meterLegend").innerHTML = legend;

  const A = S.alloc;
  const pct = (x) => num((x / Math.max(d.allowance, 0.01)) * 100, 1);
  $("#kpiGain").textContent = eur(A.gain);
  $("#kpiGainSub").textContent = t("sub_from_proceeds", { proceeds: eur(A.proceeds), n: A.sells.length });
  $("#kpiTaxable").textContent = eur(A.taxable);
  $("#kpiTaxableSub").textContent = A.exempt > 0.005 ? t("sub_exempt", { exempt: eur(A.exempt) }) : t("sub_no_exempt");
  $("#kpiAllow").textContent = eur(A.fromAllowance);
  $("#kpiAllowSub").textContent = t("sub_allow", {
    pct: pct(A.fromAllowance), free: eur(Math.max(d.allowanceLeft - A.fromAllowance, 0)) });
  $("#kpiTax").textContent = eur(A.tax);
  $("#kpiTaxBox").classList.toggle("warn-kpi", A.tax > 0.005);
  $("#kpiTaxSub").textContent = A.tax > 0.005 ? t("sub_tax", { excess: eur(A.excess) }) : t("sub_tax_none");
}

function renderCalc(d) {
  const A = S.alloc;
  const row = (op, label, val, cls = "") =>
    `<div class="calc-row ${cls}"><span class="op">${op}</span><span>${label}</span><b>${val}</b></div>`;
  const rate = num(d.taxRate * 100, 3).replace(/0+$/, "") + " %";
  let h = `<div class="calc-title"><span>${t("calc_title")}</span><span class="muted">${t("calc_orders", { n: A.sells.length })}</span></div>`;
  h += row("", t("calc_proceeds"), eur(A.proceeds));
  h += row("−", t("calc_cost"), eur(A.cost));
  h += row("−", t("calc_fees"), eur(A.fees));
  h += row("=", t("calc_gain"), eur(A.gain), "sum");
  if (A.exempt > 0.005) h += row("−", t("calc_exempt"), eur(A.exempt));
  if (A.stockLossCarried > 0.005) h += row("+", t("calc_stock_loss"), eur(A.stockLossCarried));
  h += row("=", t("calc_taxable"), eur(A.taxable), "sum green");
  h += row("−", t("calc_allow", { left: eur(d.allowanceLeft) }), eur(A.fromAllowance), "accent");
  h += row("=", t("calc_excess"), eur(A.excess), "sum");
  const P = d.taxParts;
  const pct = (x, dec = 2) => num(x * 100, dec).replace(/,?0+$/, "") + " %";
  h += row("→", t("calc_kapest", { rate: pct(P.kapest) }), eur(A.kapest), A.tax > 0.005 ? "" : "muted");
  h += row("+", t("calc_soli"), eur(A.soli), A.tax > 0.005 ? "" : "muted");
  if (P.churchRate > 0) h += row("+", t("calc_church", { rate: pct(P.churchRate, 0) }), eur(A.church), A.tax > 0.005 ? "" : "muted");
  h += row("=", t("calc_tax_total", { rate: pct(P.total, 3) }), eur(A.tax), "sum");
  h += row("=", t("calc_net"), eur(A.net), "sum" + (S.settings.mode === "withdraw" ? " green" : ""));
  h += `<div class="calc-foot">${t("calc_available", { v: eur(d.available) })}</div>`;
  $("#calc").innerHTML = h;
}

function renderOrders(d) {
  const warn = $("#shortWarn");
  if (d.short > 0.05) {
    warn.textContent = t(S.settings.mode === "withdraw" ? "short_warn_withdraw" : "short_warn", { short: eur(d.short) });
    warn.classList.remove("hidden");
  } else warn.classList.add("hidden");

  const list = $("#orderList");
  const sells = d.positions.filter((p) => p.sale && p.sale.shares > 1e-9)
    .sort((a, b) => b.sale.taxable - a.sale.taxable);
  if (!sells.length) {
    list.innerHTML = `<li class="order-empty">${esc(d.target > 0.005 ? t("orders_none_possible") : t("orders_empty"))}</li>`;
    return;
  }
  list.innerHTML = sells.map((p, i) => `
    <li class="order" data-isin="${esc(p.isin)}">
      <span class="num">${i + 1}</span>
      <div class="what">
        <strong>${esc(p.name)}</strong>
        <small><span class="badge ${p.assetClass === "FUND" ? "etf" : "stock"}">${esc(kindLabel(p.assetClass))}</span>
          <span class="isin">${esc(p.isin)}</span><button class="copy" data-copy="${esc(p.isin)}">${t("copy")}</button>
          ${p.manual ? `<span class="badge manual">${t("badge_manual")}</span>` : ""}</small>
      </div>
      <div class="qty">
        <strong>${num(p.sale.shares, 4)}</strong><button class="copy" data-copy="${num(p.sale.shares, 4)}">${t("copy")}</button>
        <small>${t("order_shares")} · ≈ ${eur(p.sale.proceeds)}</small>
      </div>
      <div class="figs">
        <div><small>${t("fig_gain")}</small><b>${eur(p.sale.gain)}</b></div>
        <div><small>${t("fig_taxable")}</small><b class="t">${eur(p.sale.taxable)}</b></div>
        <div><small>${t("fig_allow")}</small><b class="a">${eur(S.alloc.per[p.isin].fromAllowance)}</b></div>
      </div>
    </li>`).join("") + (sells.length > 1 ? `
    <li class="order total">
      <span></span>
      <div class="what"><strong>${t("total")}</strong></div>
      <div class="qty"><small>≈ ${eur(S.alloc.proceeds)}</small></div>
      <div class="figs">
        <div><small>${t("fig_gain")}</small><b>${eur(S.alloc.gain)}</b></div>
        <div><small>${t("fig_taxable")}</small><b class="t">${eur(S.alloc.taxable)}</b></div>
        <div><small>${t("fig_allow")}</small><b class="a">${eur(S.alloc.fromAllowance)}</b></div>
      </div>
    </li>` : "");
}

function ensureCard(p) {
  let card = document.getElementById("pos-" + p.isin);
  if (card) return card;
  card = document.createElement("article");
  card.className = "card pos";
  card.id = "pos-" + p.isin;
  card.dataset.isin = p.isin;
  card.innerHTML = `
    <div class="pos-head">
      <div class="pos-title">
        <span class="badge kind"></span><h3></h3><span class="isin"></span>
      </div>
      <div class="pos-price">
        <span class="price"></span>
        <button class="icon-btn edit" type="button"><svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 1 1 3 3L7 19l-4 1 1-4z"/></svg></button>
        <span class="src"></span>
      </div>
      <label class="switch"><input type="checkbox" class="incl"><span class="track"></span><span class="sw-label"></span></label>
    </div>
    <div class="pos-stats">
      <div class="stat"><span data-k="stat_shares"></span><strong class="v-shares"></strong></div>
      <div class="stat"><span data-k="stat_avg"></span><strong class="v-avg"></strong></div>
      <div class="stat"><span data-k="stat_value"></span><strong class="v-value"></strong></div>
      <div class="stat"><span data-k="stat_gain"></span><strong class="v-gain"></strong></div>
      <div class="stat"><span data-k="stat_taxable"></span><strong class="v-taxable"></strong></div>
    </div>
    <div class="fifo">
      <div class="bar"></div>
      <div class="cut hidden"><span></span></div>
      <div class="axis"><span class="a-first"></span><span class="a-mid muted"></span><span class="a-last"></span></div>
    </div>
    <div class="sell-row">
      <span class="lbl"></span>
      <input type="range" class="range" min="0" step="0.0001">
      <div class="qty-box"><input class="qty" inputmode="decimal"><span class="of"></span></div>
      <div class="mini">
        <button type="button" data-act="none"></button>
        <button type="button" data-act="all"></button>
        <button type="button" data-act="plan"></button>
      </div>
      <span class="badge mode"></span>
    </div>
    <div class="strip"></div>
    <div class="sell-meta"></div>
    <button class="link lots-toggle" type="button"></button>
    <div class="lots-wrap hidden"></div>`;
  bindCard(card);
  return card;
}

function bindCard(card) {
  const isin = card.dataset.isin;
  const range = $(".range", card);
  const qty = $(".qty", card);
  const pos = () => S.data.positions.find((x) => x.isin === isin);

  const setManual = (v) => {
    const p = pos();
    S.manual[isin] = Math.max(0, Math.min(v, p.shares));
    recalcSoon();
  };
  range.addEventListener("input", () => {
    const v = parseFloat(range.value);
    qty.value = num(v, 4);
    range.style.setProperty("--p", (v / parseFloat(range.max || 1)) * 100 + "%");
    range.classList.add("manual");
    setManual(v);
  });
  qty.addEventListener("change", () => {
    const v = parseNum(qty.value);
    if (!Number.isNaN(v)) setManual(v);
  });
  qty.addEventListener("keydown", (e) => e.key === "Enter" && qty.blur());
  $$(".mini button", card).forEach((b) => b.addEventListener("click", () => {
    const p = pos();
    if (b.dataset.act === "none") S.manual[isin] = 0;
    else if (b.dataset.act === "all") S.manual[isin] = p.shares;
    else delete S.manual[isin];
    recalc();
  }));
  $(".incl", card).addEventListener("change", (e) => {
    const ex = new Set(S.settings.excluded || []);
    if (e.target.checked) ex.delete(isin); else ex.add(isin);
    S.settings.excluded = [...ex];
    recalc();
  });
  $(".lots-toggle", card).addEventListener("click", () => {
    if (S.expanded.has(isin)) S.expanded.delete(isin); else S.expanded.add(isin);
    renderPositions(S.data);
  });
  $(".edit", card).addEventListener("click", () => editPrice(card, pos()));

  // tooltip on lots
  const bar = $(".bar", card);
  bar.addEventListener("mousemove", (e) => {
    const seg = e.target.closest(".lot");
    if (!seg) return hideTip();
    $$(".lot.hl", bar).forEach((x) => x.classList.remove("hl"));
    seg.classList.add("hl");
    showLotTip(pos(), parseInt(seg.dataset.i, 10), e.clientX, e.clientY);
  });
  bar.addEventListener("mouseleave", () => { $$(".lot.hl", bar).forEach((x) => x.classList.remove("hl")); hideTip(); });
}

function renderPositions(d) {
  const wrap = $("#positions");
  const keep = new Set(d.positions.map((p) => p.isin));
  $$(".pos", wrap).forEach((el) => !keep.has(el.dataset.isin) && el.remove());
  d.positions.forEach((p, idx) => {
    const card = ensureCard(p);
    if (wrap.children[idx] !== card) wrap.insertBefore(card, wrap.children[idx] || null);
    updateCard(card, p, d);
  });
}

function updateCard(card, p, d) {
  const sale = p.sale;
  const sold = sale ? sale.shares : 0;
  card.classList.toggle("off", p.excluded && !p.manual);

  const kb = $(".badge.kind", card);
  kb.textContent = kindLabel(p.assetClass);
  kb.className = "badge kind " + (p.assetClass === "FUND" ? "etf" : "stock");
  $("h3", card).textContent = p.name;
  $(".isin", card).textContent = p.isin;
  $$("[data-k]", card).forEach((el) => { el.textContent = t(el.dataset.k); });

  if (!$(".pos-price input", card)) {
    $(".price", card).textContent = p.price ? eur(p.price) : t("no_price_short");
  }
  const src = $(".src", card);
  src.textContent = p.quote ? `${sourceLabel(p.quote.source)} · ${fstamp(p.quote.updated)}` : "";
  src.classList.toggle("manual", !!(p.quote && p.quote.source === "manual"));
  $(".edit", card).title = t("edit_price");
  $(".incl", card).checked = !p.excluded;
  $(".sw-label", card).textContent = t("in_plan");

  $(".v-shares", card).textContent = num(p.shares, 4);
  $(".v-avg", card).textContent = eur(p.avg);
  $(".v-value", card).textContent = eur(p.value);
  const g = $(".v-gain", card);
  g.innerHTML = p.gain === null ? "–" :
    `<span class="${p.gain >= 0 ? "up" : "down"}">${signed(p.gain)} €</span><small>${signed(p.gain / p.cost * 100, 1)} %</small>`;
  $(".v-taxable", card).textContent = eur(p.taxable);

  renderBar(card, p);

  // sell controls
  const range = $(".range", card);
  range.max = p.shares;
  if (document.activeElement !== range) range.value = sold;
  range.style.setProperty("--p", (sold / p.shares) * 100 + "%");
  range.classList.toggle("manual", p.manual);
  range.disabled = !p.price;
  const qty = $(".qty", card);
  if (document.activeElement !== qty) qty.value = num(sold, 4);
  $(".of", card).textContent = "/ " + num(p.shares, 4);
  $(".lbl", card).textContent = t("sell");
  const [bNone, bAll, bPlan] = $$(".mini button", card);
  bNone.textContent = t("btn_none"); bAll.textContent = t("btn_all"); bPlan.textContent = t("btn_plan");
  bPlan.classList.toggle("hidden", !p.manual);
  const mb = $(".badge.mode", card);
  mb.className = "badge mode " + (p.manual ? "manual" : p.excluded ? "" : "auto");
  mb.textContent = p.manual ? t("badge_manual") : p.excluded ? t("badge_excluded") : t("badge_auto");

  const strip = $(".strip", card);
  const meta = $(".sell-meta", card);
  if (!p.price || !(sale && sale.shares > 1e-9)) {
    strip.classList.add("hidden");
    meta.innerHTML = esc(p.price ? t("nothing_sold") : t("no_price"));
  } else {
    const al = S.alloc.per[p.isin] || { fromAllowance: 0, excess: 0, tax: 0 };
    const exemptPct = Math.round((1 - p.tf) * 100);
    const cell = (label, val, cls = "", sub = "") =>
      `<div class="cell ${cls}"><small>${label}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</div>`;
    let h = cell(t("cell_proceeds"), eur(sale.proceeds)) + "<i>−</i>" +
      cell(t("cell_cost"), eur(sale.cost)) + "<i>−</i>" +
      cell(t("cell_fee"), eur(sale.fee)) + "<i>=</i>" +
      cell(t("cell_gain"), eur(sale.gain), "strong");
    if (exemptPct > 0) h += "<i>−</i>" + cell(t("cell_exempt", { pct: exemptPct }), eur(sale.gain - sale.taxable));
    h += "<i>=</i>" + cell(t("cell_taxable"), eur(sale.taxable), "strong green") + "<i>→</i>" +
      cell(t("cell_allow"), eur(al.fromAllowance), "accent",
        t("cell_allow_pct", { pct: num((al.fromAllowance / Math.max(d.allowance, 0.01)) * 100, 1) }));
    if (al.excess > 0.005) h += cell(t("cell_tax"), eur(al.tax), "warn", t("cell_tax_on", { excess: eur(al.excess) }));
    strip.innerHTML = h;
    strip.classList.remove("hidden");
    meta.innerHTML = `<span>${t("sum_lots", { n: sale.lastLot + 1, date: fdate(p.lots[sale.lastLot].date) })}</span>` +
      `<span>${t("meta_avg_cost", { v: eur(sale.cost / sale.shares) })}</span>`;
  }

  const open = S.expanded.has(p.isin);
  $(".lots-toggle", card).textContent = (open ? t("hide_lots") : t("show_lots")) + ` (${p.lots.length})`;
  const lw = $(".lots-wrap", card);
  lw.classList.toggle("hidden", !open);
  if (open) renderLots(lw, p, d);
}

function renderBar(card, p) {
  const bar = $(".bar", card);
  const sells = p.sale ? p.sale.lotSells : [];
  bar.innerHTML = p.lots.map((l, i) => {
    const loss = p.price && p.price < l.cost;
    const f = sells[i] ? Math.min(sells[i] / l.shares, 1) * 100 : 0;
    return `<div class="lot${i % 2 ? " alt" : ""}${loss ? " loss" : ""}" data-i="${i}" style="flex:${l.shares} 1 0">` +
      (f > 0 ? `<div class="s" style="width:${f}%"></div>` : "") + `</div>`;
  }).join("");
  const cut = $(".cut", card);
  const sold = p.sale ? p.sale.shares : 0;
  if (sold > 1e-9) {
    const pct = (sold / p.shares) * 100;
    cut.classList.remove("hidden");
    cut.style.left = pct + "%";
    cut.classList.toggle("end", pct > 85);
    cut.classList.toggle("start", pct < 12);
    $("span", cut).textContent = t("cut_label", { shares: num(sold, 4), date: fdate(p.lots[p.sale.lastLot].date) });
  } else cut.classList.add("hidden");
  $(".a-first", card).textContent = t("axis_oldest", { date: fdate(p.lots[0].date) });
  $(".a-last", card).textContent = t("axis_newest", { date: fdate(p.lots[p.lots.length - 1].date) });
  $(".a-mid", card).textContent = t("n_lots", { n: p.lots.length });
}

function renderLots(wrap, p, d) {
  const sells = p.sale ? p.sale.lotSells : [];
  let cum = p.sale ? -d.fee * p.tf : 0;
  const rows = p.lots.map((l, i) => {
    const take = sells[i] || 0;
    const gps = p.price ? p.price - l.cost : null;
    if (gps !== null && take) cum += gps * take * p.tf;
    const cls = take >= l.shares - 1e-9 && take > 0 ? "full" : take > 0 ? "part" : "";
    return `<tr class="${cls}"><td>${i + 1}</td><td>${fdate(l.date)}</td><td>${num(l.shares, 4)}</td>
      <td>${num(l.cost)}</td><td class="${gps < 0 ? "neg" : ""}">${gps === null ? "–" : signed(gps)}</td>
      <td class="${gps < 0 ? "neg" : ""}">${gps === null ? "–" : signed(gps * l.shares)}</td>
      <td>${take ? num(take, 4) : ""}</td><td>${num(l.shares - take, 4)}</td><td>${take ? num(cum) : ""}</td></tr>`;
  }).join("");
  const head = ["n", "date", "shares", "cost", "gps", "lgain", "sell", "keep", "cum"].map((k) => `<th>${t("lcol_" + k)}</th>`).join("");
  const scroll = wrap.scrollTop;
  wrap.innerHTML = `<table class="lots"><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table>`;
  wrap.scrollTop = scroll;
}

/* ------------------------------------------------------------------ pie chart */
function pieSegments(d) {
  const A = S.alloc;
  const basis = S.pieBasis || "proceeds";
  const segs = [];
  const netGain = A.gain - A.tax;
  if (basis === "proceeds") {
    if (netGain >= 0) {
      segs.push({ key: "cost", v: A.cost, c: "var(--pie-cost)" });
      segs.push({ key: "netgain", v: netGain, c: "var(--gain)" });
    } else {
      segs.push({ key: "net", v: Math.max(A.net, 0), c: "var(--gain)" });
    }
  } else {
    segs.push({ key: "netgain", v: Math.max(netGain, 0), c: "var(--gain)" });
  }
  segs.push({ key: "fees", v: A.fees, c: "var(--pie-fees)" });
  segs.push({ key: "kapest", v: A.kapest, c: "var(--pie-kapest)" });
  segs.push({ key: "soli", v: A.soli, c: "var(--pie-soli)" });
  if (d.taxParts.churchRate > 0) segs.push({ key: "church", v: A.church, c: "var(--pie-church)" });
  const total = basis === "proceeds" ? A.proceeds : Math.max(A.gain + A.fees, 0);
  return { basis, segs: segs.filter((x) => x.v > 0.005), total };
}

function renderPie(d) {
  const { basis, segs, total } = pieSegments(d);
  $$("#pieSeg button").forEach((b) => b.classList.toggle("on", b.dataset.basis === basis));
  const svg = $("#pie");
  const legend = $("#pieLegend");
  const A = S.alloc;
  const center = () => {
    if (basis === "proceeds") {
      $("#pieLabel").textContent = t("pie_center_net");
      $("#pieValue").textContent = eur(A.net);
      $("#pieSub").textContent = t("pie_center_of", { total: eur(total, 0) });
    } else {
      $("#pieLabel").textContent = t("pie_center_netgain");
      $("#pieValue").textContent = eur(A.gain - A.tax);
      $("#pieSub").textContent = t("pie_center_of", { total: eur(total, 0) });
    }
  };
  if (total <= 0.005 || !segs.length) {
    svg.innerHTML = `<circle class="track" cx="100" cy="100" r="74"></circle>`;
    legend.innerHTML = `<li class="pie-empty">${esc(t(basis === "gain" && A.sells.length ? "pie_no_gain" : "pie_empty"))}</li>`;
    $("#pieLabel").textContent = ""; $("#pieValue").textContent = "–"; $("#pieSub").textContent = "";
    return;
  }
  const R = 74, C = 2 * Math.PI * R;
  let offset = 0;
  svg.innerHTML = `<circle class="track" cx="100" cy="100" r="${R}"></circle>` + segs.map((x, i) => {
    const len = (x.v / total) * C;
    const el = `<circle class="seg" data-i="${i}" cx="100" cy="100" r="${R}" stroke="${x.c}"
      stroke-dasharray="${Math.max(len - 0.6, 0.01)} ${C}" stroke-dashoffset="${-offset}"></circle>`;
    offset += len;
    return el;
  }).join("");
  legend.innerHTML = segs.map((x, i) => `<li data-i="${i}"><i style="background:${x.c}"></i>
      <span>${t("pie_" + x.key)}</span><b>${eur(x.v)}<small>${num((x.v / total) * 100, 1)} %</small></b></li>`).join("") +
    `<li class="total"><i></i><span>${t(basis === "proceeds" ? "pie_total_proceeds" : "pie_total_gain")}</span><b>${eur(total)}</b></li>`;
  center();

  const focus = (i) => {
    svg.classList.toggle("hovering", i !== null);
    $$("circle.seg", svg).forEach((c) => c.classList.toggle("on", c.dataset.i === String(i)));
    $$("li[data-i]", legend).forEach((l) => l.classList.toggle("on", l.dataset.i === String(i)));
    if (i === null) return center();
    const x = segs[i];
    $("#pieLabel").textContent = t("pie_" + x.key);
    $("#pieValue").textContent = eur(x.v);
    $("#pieSub").textContent = t("pie_center_pct", { pct: num((x.v / total) * 100, 1) });
  };
  $$("circle.seg", svg).forEach((c) => {
    c.addEventListener("mouseenter", () => focus(parseInt(c.dataset.i, 10)));
    c.addEventListener("mouseleave", () => focus(null));
  });
  $$("li[data-i]", legend).forEach((l) => {
    l.addEventListener("mouseenter", () => focus(parseInt(l.dataset.i, 10)));
    l.addEventListener("mouseleave", () => focus(null));
  });
}

/* ------------------------------------------------------------------ price edit */
function editPrice(card, p) {
  const box = $(".pos-price", card);
  if ($("input", box)) return;
  const priceEl = $(".price", box);
  const input = document.createElement("input");
  input.value = p.price ? num(p.price, 4) : "";
  input.placeholder = "0,00";
  priceEl.textContent = "";
  priceEl.appendChild(input);
  input.focus();
  input.select();
  let done = false;
  const finish = async (save) => {
    if (done) return;
    done = true;
    const raw = input.value.trim();
    input.remove();
    if (save) {
      const v = parseNum(raw);
      try {
        if (raw === "") { await api("/api/price", { isin: p.isin, price: null }); toast(t("price_cleared")); }
        else if (!Number.isNaN(v) && v > 0) { await api("/api/price", { isin: p.isin, price: v }); toast(t("price_saved")); }
      } catch (e) { toast(e.message); }
    }
    priceEl.textContent = p.price ? eur(p.price) : t("no_price_short");
    recalc();
  };
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") finish(true);
    if (e.key === "Escape") finish(false);
  });
  input.addEventListener("blur", () => finish(true));
}

/* ------------------------------------------------------------------ tooltip */
function showLotTip(p, i, x, y) {
  const l = p.lots[i];
  const tip = $("#tooltip");
  const sold = p.sale ? p.sale.lotSells[i] || 0 : 0;
  const gps = p.price ? p.price - l.cost : null;
  tip.innerHTML = `<b>${t("tip_lot", { n: i + 1, date: fdate(l.date) })}</b><br>
    ${t("tip_shares", { shares: num(l.shares, 4), cost: num(l.cost) })}<br>
    ${gps === null ? "" : `<span class="${gps >= 0 ? "g" : "r"}">${t("tip_gain", { gps: signed(gps), lot: signed(gps * l.shares) })}</span><br>`}
    ${t("tip_sell", { sold: num(sold, 4) })}`;
  tip.classList.remove("hidden");
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.min(x + 14, innerWidth - w - 8) + "px";
  tip.style.top = (y + h + 24 > innerHeight ? y - h - 12 : y + 16) + "px";
}
function hideTip() { $("#tooltip").classList.add("hidden"); }

/* ------------------------------------------------------------------ order list actions */
document.addEventListener("click", async (e) => {
  const copy = e.target.closest(".copy");
  if (copy) {
    e.stopPropagation();
    try { await navigator.clipboard.writeText(copy.dataset.copy); toast(t("copied", { v: copy.dataset.copy }), 1800); }
    catch { toast(copy.dataset.copy); }
    return;
  }
  const order = e.target.closest(".order");
  if (order) {
    const card = document.getElementById("pos-" + order.dataset.isin);
    if (card) {
      card.scrollIntoView({ behavior: "smooth", block: "center" });
      card.classList.add("flash");
      setTimeout(() => card.classList.remove("flash"), 1200);
    }
  }
});

init().catch((e) => toast(e.message, 10000));
