/* NEW-B dashboard: single-page app. Data: site/data/*.json written by engine/daily_run.py after each close. */
'use strict';
const FILES = ['meta', 'summary', 'equity', 'returns', 'trades', 'positions', 'orders', 'watchlist', 'pipeline', 'examples',
  'scorecard', 'risk', 'research'];
const D = {};
const ST = { capital: +localStorage.getItem('capital') || 1000000, tradeFilter: { period: 'all', view: 'portfolio', exit: 'all' },
  eqScale: 'log', wlSel: null, sorts: {} };
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

/* ------------------------------------------------------------------ formatting */
const nf = (d) => new Intl.NumberFormat('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
const num = (v, d = 0) => v == null || isNaN(v) ? '–' : nf(d).format(v);
const px = v => v == null ? '–' : '₹' + num(v, 2);
const inr = v => {
  if (v == null || isNaN(v)) return '–';
  const a = Math.abs(v), s = v < 0 ? '−' : '';
  if (a >= 1e7) return s + '₹' + num(a / 1e7, 2) + ' Cr';
  if (a >= 1e5) return s + '₹' + num(a / 1e5, 2) + ' L';
  return s + '₹' + num(a, 0);
};
const pct = (v, d = 1, sign = true) => v == null || isNaN(v) ? '–' : (sign && v > 0 ? '+' : v < 0 ? '−' : '') + num(Math.abs(v), d) + '%';
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dt = s => { if (!s) return '–'; const [y, m, d] = s.slice(0, 10).split('-'); return `${+d} ${MON[+m - 1]} ${y}`; };
const dts = s => { if (!s) return '–'; const [y, m, d] = s.slice(0, 10).split('-'); return `${+d} ${MON[+m - 1]}`; };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tick = s => s ? s.replace(/\.(NS|BO)$/, '') : '';
const ymd = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const nextSession = s => { const d = new Date(s + 'T00:00:00'); do { d.setDate(d.getDate() + 1); } while (d.getDay() === 0 || d.getDay() === 6); return ymd(d); };
/* clean ₹ ticks for log-scale money axes: 10L, 20L, 50L, 1Cr ... */
const moneyLogAxis = (vals) => {
  const v = vals.flat().filter(x => x > 0), lo = Math.min(...v), hi = Math.max(...v), t = [];
  for (let p = 1e4; p <= 1e10; p *= 10) for (const m of [1, 2, 5]) if (p * m >= lo / 1.3 && p * m <= hi * 1.3) t.push(p * m);
  return { type: 'log', tickvals: t, ticktext: t.map(x => inr(x).replace('.00', '')) };
};
const moneyLinAxis = (vals) => {
  const hi = Math.max(...vals.flat().filter(x => x > 0)), raw = hi / 6, p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map(m => m * p).find(x => x >= raw), t = [];
  for (let x = 0; x <= hi * 1.05; x += step) t.push(x);
  return { type: 'linear', tickvals: t, ticktext: t.map(x => x ? inr(x).replace('.00', '') : '0') };
};
const dayName = s => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(s + 'T00:00:00').getDay()];
const sum = a => a.reduce((x, y) => x + y, 0);
const mean = a => a.length ? sum(a) / a.length : null;
const median = a => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const quant = (a, q) => { const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.max(0, Math.round(q * (s.length - 1))))]; };

const EXIT = {
  trail_profit: { label: 'Trailing exit in profit', short: 'Trail (profit)', c: '--c1' },
  trail_loss: { label: 'Trailing exit below entry', short: 'Trail (loss)', c: '--c2' },
  stop: { label: 'Hit the 15% stop', short: '15% stop', c: '--c3' },
  open: { label: 'Still open', short: 'Open', c: '--c4' },
};
const BENCH_ORDER = ['Nifty 50', 'Nifty 500', 'Nifty Midcap 50', 'Nifty Smallcap 250'];
const SERIES_C = { 'NEW-B strategy': '--c1', 'Nifty 50': '--c2', 'Nifty 500': '--c3', 'Nifty Midcap 50': '--c4', 'Nifty Smallcap 250': '--c5' };
const chipExit = k => `<span class="chip"><i style="background:${css(EXIT[k]?.c || '--axis')}"></i>${EXIT[k]?.short || k}</span>`;
const flagChip = (t, title) => `<span class="chip flag" title="${esc(title)}">⚑ ${t}</span>`;
const name = (r) => `${esc(r.name)}<span class="sym">${esc(tick(r.symbol))}</span>`;

/* ------------------------------------------------------------------ plotly helpers */
function baseLayout(extra = {}) {
  const ink = css('--ink'), ink2 = css('--ink2'), grid = css('--grid'), axis = css('--axis'), surf = css('--surface');
  const ax = { gridcolor: grid, linecolor: axis, zerolinecolor: axis, tickfont: { color: ink2, size: 12 }, title: { font: { color: ink2, size: 12 } }, automargin: true };
  const L = {
    font: { family: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif', color: ink, size: 13 },
    paper_bgcolor: surf, plot_bgcolor: surf, margin: { l: 56, r: 16, t: 10, b: 40 },
    xaxis: { ...ax, showgrid: false }, yaxis: { ...ax },
    legend: { orientation: 'h', x: 0, y: 1.02, yanchor: 'bottom', font: { color: ink, size: 12 }, bgcolor: 'rgba(0,0,0,0)' },
    hoverlabel: { bgcolor: surf, bordercolor: axis, font: { color: ink, size: 12.5 } }, hovermode: 'closest', showlegend: false,
  };
  for (const [k, v] of Object.entries(extra)) L[k] = (k === 'xaxis' || k === 'yaxis' || k === 'legend' || k === 'margin') ? { ...L[k], ...v } : v;
  return L;
}
const CFG = { displayModeBar: false, responsive: true };

function chartCard(id, title, sub = '', { cls = '', caption = '', tools = '' } = {}) {
  return `<div class="card" id="card-${id}"><div class="chart-head"><div><h3>${title}</h3>${sub ? `<div class="sub">${sub}</div>` : ''}</div>
    <div class="chart-tools">${tools}<button class="btn" data-tbl="${id}" title="Show the numbers behind this chart">Table</button></div></div>
    <div class="chart ${cls}" id="${id}"></div><div class="chart-table" id="${id}-tbl"></div>${caption ? `<div class="caption">${caption}</div>` : ''}</div>`;
}
function draw(id, traces, layout, table) {
  const el = document.getElementById(id); if (!el || !window.Plotly) return;
  Plotly.react(el, traces, baseLayout(layout), CFG);
  if (table) document.getElementById(id + '-tbl').innerHTML = tableHTML(table.cols, table.rows);
}

/* ------------------------------------------------------------------ tables */
function tableHTML(cols, rows, { id = '', click = false, sel = null } = {}) {
  if (!rows.length) return '<div class="empty">Nothing to show.</div>';
  const s = ST.sorts[id];
  if (id && s) {
    const c = cols.find(c => c.k === s.k);
    const val = r => c && c.sv ? c.sv(r) : r[s.k];
    rows = [...rows].sort((a, b) => { const x = val(a), y = val(b); if (x == null) return 1; if (y == null) return -1; return (x > y ? 1 : x < y ? -1 : 0) * s.dir; });
  }
  const th = cols.map(c => `<th class="${c.l ? 'l' : ''} ${id ? 'sortable' : ''}" data-k="${c.k}" ${c.title ? `title="${esc(c.title)}"` : ''}>${c.label}${s && s.k === c.k ? (s.dir > 0 ? ' ▲' : ' ▼') : ''}</th>`).join('');
  const tr = rows.map((r, i) => `<tr class="${click ? 'clickable' : ''} ${sel != null && r.symbol === sel ? 'selected' : ''}" data-i="${esc(r.symbol ?? i)}">` +
    cols.map(c => `<td class="${c.l ? 'l' : ''}">${c.f ? c.f(r[c.k], r) : esc(r[c.k] ?? '–')}</td>`).join('') + '</tr>').join('');
  return `<div class="tbl-wrap"><table data-tid="${id}"><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div>`;
}
function mountTable(el, cols, rows, opts = {}) {
  const render = () => {
    el.innerHTML = tableHTML(cols, rows, opts);
    if (opts.id) $$('th.sortable', el).forEach(th => th.onclick = () => {
      const k = th.dataset.k, cur = ST.sorts[opts.id];
      ST.sorts[opts.id] = { k, dir: cur && cur.k === k ? -cur.dir : -1 }; render();
    });
    if (opts.onClick) $$('tr.clickable', el).forEach(tr => tr.onclick = () => opts.onClick(tr.dataset.i));
  };
  render(); return render;
}

/* ------------------------------------------------------------------ shared chart builders */
function candles(id, ch, lines = [], marks = [], { range = null } = {}) {
  const up = css('--pos'), dn = css('--neg');
  const tr = [{
    type: 'candlestick', x: ch.d, open: ch.o, high: ch.h, low: ch.l, close: ch.c, name: 'Price',
    increasing: { line: { color: up, width: 1 }, fillcolor: up }, decreasing: { line: { color: dn, width: 1 }, fillcolor: dn },
    showlegend: true, hoverinfo: 'x+text', text: ch.d.map((_, i) => `O ${num(ch.o[i], 2)}  H ${num(ch.h[i], 2)}  L ${num(ch.l[i], 2)}  C ${num(ch.c[i], 2)}`),
  }];
  for (const L of lines) tr.push({
    type: 'scatter', mode: 'lines', name: L.name, x: L.x || ch.d, y: L.y || ch.d.map(() => L.v), line: { color: css(L.c), width: 2, dash: L.dash || 'solid', shape: L.shape || 'linear' },
    hovertemplate: `${L.name}: ₹%{y:,.2f}<extra></extra>`,
  });
  for (const M of marks) tr.push({
    type: 'scatter', mode: 'markers', name: M.name, x: [M.x], y: [M.y], marker: { size: 12, symbol: M.symbol, color: css(M.c), line: { color: css('--surface'), width: 2 } },
    hovertemplate: `${M.name}: ₹%{y:,.2f} on %{x|%d %b %Y}<extra></extra>`,
  });
  draw(id, tr, {
    showlegend: true, hovermode: 'x unified', margin: { l: 60, r: 14, t: 30, b: 34 },
    xaxis: ch.d.length < 25 ? { type: 'category', rangeslider: { visible: false }, tickvals: ch.d, ticktext: ch.d.map(dts) }
      : { type: 'date', rangeslider: { visible: false }, rangebreaks: [{ bounds: ['sat', 'mon'] }], ...(range ? { range } : {}) },
    yaxis: { tickprefix: '₹', tickformat: ',.0f' },
  }, {
    cols: [{ k: 'd', label: 'Date', l: 1, f: dt }, { k: 'o', label: 'Open', f: v => num(v, 2) }, { k: 'h', label: 'High', f: v => num(v, 2) },
      { k: 'l', label: 'Low', f: v => num(v, 2) }, { k: 'c', label: 'Close', f: v => num(v, 2) }],
    rows: ch.d.map((d, i) => ({ d, o: ch.o[i], h: ch.h[i], l: ch.l[i], c: ch.c[i] })).reverse(),
  });
}
function histogram(id, values, { binw, start, xlabel, color = '--c1', marks = [], fmt = v => pct(v, 0, false) }) {
  const counts = {}; values.forEach(v => { const b = Math.floor((v - start) / binw); counts[b] = (counts[b] || 0) + 1; });
  const keys = Object.keys(counts).map(Number).sort((a, b) => a - b), xs = [], ys = [];
  for (let b = keys[0]; b <= keys[keys.length - 1]; b++) { xs.push(start + b * binw + binw / 2); ys.push(counts[b] || 0); }
  const shapes = marks.map(m => ({ type: 'line', x0: m.x, x1: m.x, y0: 0, y1: 1, yref: 'paper', line: { color: css('--ink'), width: 1.5, dash: m.dash || 'dash' } }));
  const ann = marks.map(m => ({ x: m.x, y: 1, yref: 'paper', text: m.label, showarrow: false, yanchor: 'bottom', font: { size: 11.5, color: css('--ink') }, bgcolor: css('--surface') }));
  draw(id, [{ type: 'bar', x: xs, y: ys, width: binw * 0.9, marker: { color: css(color) }, hovertemplate: `%{customdata}<br>%{y} cases<extra></extra>`, customdata: xs.map(x => `${fmt(x - binw / 2)} to ${fmt(x + binw / 2)}`) }],
    { xaxis: { title: { text: xlabel }, showgrid: false }, yaxis: { title: { text: 'Count' } }, shapes, annotations: ann, bargap: 0.1, margin: { t: 26 } },
    { cols: [{ k: 'r', label: 'Range', l: 1 }, { k: 'n', label: 'Count' }], rows: xs.map((x, i) => ({ r: `${fmt(x - binw / 2)} to ${fmt(x + binw / 2)}`, n: ys[i] })) });
}

/* ------------------------------------------------------------------ page shell */
function head(title, lead, explain) {
  return `<div class="page-head"><h1>${title}</h1>${lead ? `<p class="lead">${lead}</p>` : ''}</div>${explain ? `<div class="explain">${explain}</div>` : ''}`;
}
const kpi = (label, value, note = '') => `<div class="kpi"><div class="label">${label}</div><div class="value">${value}</div>${note ? `<div class="note">${note}</div>` : ''}</div>`;
const footer = () => `<div class="footer">Data as of the close of ${dt(D.meta.as_of)} · built ${esc(D.meta.built_at)} · Model portfolio started with ₹10 lakh on 22 Jan 2018, simulated with the frozen rules and 0.25% cost per side.
  Past results, especially backtested ones, do not guarantee future returns. This is a research tool, not investment advice.</div>`;

/* ================================================================== PAGES */
const PAGES = {};

/* ------------------------------------------------------------------ Overview */
PAGES.overview = () => {
  const s = D.summary, o = D.orders, ns = nextSession(s.as_of);
  const sells = o.sell_next_open.length, buys = o.free_slots > 0 ? o.buy.length : 0;
  let st, icon, title, text;
  if (sells) { st = 'st-serious'; icon = '!'; title = `${sells} position${sells > 1 ? 's' : ''} to sell at ${dayName(ns)}'s open`; text = o.sell_next_open.map(x => esc(x.name)).join(', ') + ' closed below the trailing exit line.'; }
  else if (o.free_slots > 0) { st = 'st-info'; icon = '↑'; title = `${o.free_slots} free slot${o.free_slots > 1 ? 's' : ''}: ${buys} buy-stop orders ready for ${dayName(ns)}`; text = 'Orders only fill if a stock trades above its trigger price.'; }
  else { st = 'st-good'; icon = '✓'; title = `All ${s.slots} slots are full: nothing new to buy on ${dayName(ns)}`; text = `${o.protect.length} positions are being held. Each one has an exit line; nothing has crossed it.`; }
  const inv = s.invested / s.equity * 100;
  return head('NEW-B: buying fresh IPOs that break out', `A fixed set of rules that buys newly listed Indian mainboard stocks when they rise above the highest price of their first three trading days, and sells them with a trailing 15% safety net. The model portfolio below follows those rules exactly, every day.`) +
    `<div class="banner"><div class="icon ${st}">${icon}</div><div><h3>${title}</h3><p>${text} <a href="#today">See the order sheet →</a></p></div></div>
    <div class="kpis">
      ${kpi('Model portfolio today', inr(s.final), `started at ₹10 L on ${dt(s.start)}`)}
      ${kpi('Return per year (CAGR)', pct(s.cagr, 1, false), `Nifty 500: ${pct(s.bench['Nifty 500'].cagr, 1, false)}`)}
      ${kpi('Worst fall from a peak', pct(s.maxdd, 1), `Nifty 500: ${pct(s.bench['Nifty 500'].maxdd, 1)}`)}
      ${kpi('Trades won', pct(s.win_rate, 0, false), `${s.trades} closed trades`)}
      ${kpi('Slots in use', `${s.open} / ${s.slots}`, `${pct(inv, 0, false)} of money invested`)}
      ${kpi('Now vs peak', s.current_dd > -0.05 ? 'At a high' : pct(s.current_dd, 1), 'how far below its best value')}
    </div>
    <h2>The idea in four steps</h2>
    <div class="steps">
      <div class="step"><h3>A company lists</h3><p>Every new mainboard IPO on NSE/BSE is tracked from its first trading day. SME IPOs are ignored.</p></div>
      <div class="step"><h3>Its first 3 days set a level</h3><p>The highest price reached in the first three sessions becomes the stock's <b>level</b>.</p></div>
      <div class="step"><h3>Buy when it breaks out</h3><p>From day 4 (up to day 180), a buy-stop order fills the moment the price trades above the level.</p></div>
      <div class="step"><h3>Exit with a safety net</h3><p>Sell if it falls 15% below the buy price, or closes 15% below its highest close since buying.</p></div>
    </div>
    <div class="split">
      ${chartCard('ov-eq', 'Growth of ₹10 lakh', 'NEW-B model portfolio vs the Nifty 500 index (log scale: equal distances = equal % moves)')}
      <div class="card"><h3>What this means in plain words</h3>
        <ul class="list">
          <li><b>About half the trades lose.</b> ${pct(s.win_rate, 0, false)} win. Losers are cut early (average ${pct(s.avg_loss, 1)}), while winners are allowed to run (average ${pct(s.avg_win, 1)}).</li>
          <li><b>A few big winners pay for everything.</b> The 10 best trades produced about ${pct(D.risk.concentration['10'], 0, false)} of all profit.</li>
          <li><b>The backtest is not a promise.</b> The ${pct(s.cagr, 0, false)} per year is a simulation. Missed trades, slippage and a quieter IPO market make <b>20–30% a year</b> a more realistic hope, with losing years possible. <a href="#risk">Read Risk &amp; luck →</a></li>
          <li><b>Tested honestly.</b> The rules were chosen using 2018–23 and then checked on 2024–26, which they had never seen: ${pct(s.cagr_18_23, 1, false)} vs ${pct(s.cagr_24_26, 1, false)} a year.</li>
        </ul></div>
    </div>
    <h2>Where to go next</h2>
    <div class="pagelinks">
      <a href="#today"><b>Today's orders</b><span>Exactly what to place before the next open, sized for your capital.</span></a>
      <a href="#positions"><b>Open positions</b><span>Each holding on a chart with its buy price, stop and trailing exit line.</span></a>
      <a href="#watchlist"><b>Watchlist</b><span>Recent IPOs that have not broken out yet, and how close they are.</span></a>
      <a href="#pipeline"><b>IPO pipeline</b><span>Upcoming listings and where each new stock is in its journey.</span></a>
      <a href="#performance"><b>Performance</b><span>Year by year, month by month, against four Nifty indices.</span></a>
      <a href="#trades"><b>Trade history</b><span>Every trade since 2018 with filters, charts and exit reasons.</span></a>
      <a href="#how"><b>How it works</b><span>The full rules with real worked examples on charts.</span></a>
      <a href="#risk"><b>Risk &amp; luck</b><span>How much of the result is skill, how much is luck, and what to expect.</span></a>
    </div>` + footer();
};
PAGES.overview.after = () => {
  const e = D.equity, b = e.bench['Nifty 500'];
  draw('ov-eq', [
    { x: e.dates, y: e.strategy, name: 'NEW-B strategy', type: 'scatter', mode: 'lines', line: { color: css('--c1'), width: 2 }, hovertemplate: 'NEW-B: %{customdata}<extra></extra>', customdata: e.strategy.map(inr) },
    { x: e.dates, y: b, name: 'Nifty 500', type: 'scatter', mode: 'lines', line: { color: css('--c3'), width: 2 }, hovertemplate: 'Nifty 500: %{customdata}<extra></extra>', customdata: b.map(inr) },
  ], { showlegend: true, hovermode: 'x unified', yaxis: moneyLogAxis([e.strategy, b]), margin: { t: 30 } },
  { cols: [{ k: 'y', label: 'Year end', l: 1 }, { k: 's', label: 'NEW-B', f: inr }, { k: 'b', label: 'Nifty 500', f: inr }], rows: yearEnds(e.dates, [e.strategy, b]).map(r => ({ y: r.y, s: r.v[0], b: r.v[1] })) });
};
function yearEnds(dates, series) {
  const out = []; for (let i = 0; i < dates.length; i++) if (i === dates.length - 1 || dates[i + 1].slice(0, 4) !== dates[i].slice(0, 4)) out.push({ y: dates[i].slice(0, 4) + (i === dates.length - 1 ? ' (now)' : ''), v: series.map(s => s[i]) });
  return out;
}

/* ------------------------------------------------------------------ Today */
PAGES.today = () => {
  const o = D.orders, ns = nextSession(o.as_of), cap = ST.capital;
  const scale = cap / o.equity;
  const sec = (t, sub, body) => `<div class="card"><h3>${t}</h3><div class="sub">${sub}</div>${body}</div>`;
  const sell = o.sell_next_open.length ? tableHTML([
    { k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) }, { k: 'entry_px', label: 'Bought at', f: px }, { k: 'exit_px', label: 'Close today', f: px },
    { k: 'ret', label: 'Result', f: v => pct(v) }], o.sell_next_open) : '<div class="empty">No position closed below its exit line today. Nothing to sell.</div>';
  const filled = o.filled_today.length ? tableHTML([
    { k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) }, { k: 'entry_px', label: 'Filled at', f: px }, { k: 'stop', label: 'Place stop-loss at', f: px }], o.filled_today)
    : '<div class="empty">No buy order filled today.</div>';
  const stopped = o.stopped_today.length ? `<p class="muted">Stopped out today (already sold by the stop-loss order): ${o.stopped_today.map(x => `${esc(x.name)} ${pct(x.ret)}`).join(', ')}.</p>` : '';
  const prot = tableHTML([
    { k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) },
    { k: 'qty', label: 'Shares (your capital)', f: (v, r) => num(Math.floor(r.qty * scale)), title: 'Model quantity scaled to your capital' },
    { k: 'entry_px', label: 'Bought at', f: px }, { k: 'last', label: 'Last close', f: px },
    { k: 'hard_stop', label: 'Stop-loss order', f: px, title: 'Keep a stop-loss (SL-M) order here at all times: it sells intraday if the price touches it' },
    { k: 'trail', label: 'Trailing exit line', f: px, title: '15% below the highest close since buying. Checked at the close.' },
    { k: 'room_pct', label: 'Room to exit', f: v => pct(v), title: 'How far the price can fall before the exit triggers' },
  ], o.protect);
  const buyRows = o.buy.map(b => {
    const amt = Math.min(cap * b.vol_size_pct / 100, 0.05 * b.tv_med20);
    return { ...b, amt, qty: Math.floor(amt / b.trigger) };
  });
  const buyTbl = tableHTML([
    { k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) + (r.flag_discount ? ' ' + flagChip('discount', 'Listed >10% below issue price (logged, not a rule)') : '') },
    { k: 'trigger', label: 'Trigger', f: px, title: 'Buy-stop trigger: one tick above the level' },
    { k: 'limit', label: 'Limit', f: px, title: 'Do not pay more than this (trigger + 2%)' },
    { k: 'last', label: 'Last close', f: px }, { k: 'distance_pct', label: 'Distance', f: v => pct(v), title: 'Last close vs the level' },
    { k: 'vol_size_pct', label: 'Size', f: v => pct(v, 1, false), title: 'Share of capital: 15% × 3.92 / this stock\'s volatility, kept within 5–30%' },
    { k: 'amt', label: 'Amount', f: inr }, { k: 'qty', label: 'Shares', f: v => num(v) },
    { k: 'sessions_left', label: 'Days left', title: 'Sessions left in the 180-session entry window' },
  ], buyRows);
  const full = o.free_slots <= 0;
  return head(`Order sheet for ${dayName(ns)}, ${dt(ns)}`, `Everything to do before the market opens, computed from the close of ${dt(o.as_of)}. Enter your capital and every quantity is recalculated for you.`,
    `<b>How to use this page</b>Work from top to bottom: (1) sell what must be sold, (2) protect what you hold, (3) place buy-stop orders only if a slot is free. Most days nothing changes: that is normal.`) +
    `<div class="card calc"><label for="cap"><b>Your capital</b></label><input id="cap" type="number" min="10000" step="10000" value="${cap}">
     <span class="muted">= ${inr(cap)}. Saved in this browser only. The model portfolio is ${inr(o.equity)}, so quantities are scaled by ${num(scale, 4)}.</span></div>
    ${sec('1 · Sell at the open', 'These closed below their trailing exit line today. The backtest sold at that close; in practice sell at the next open.', sell + stopped)}
    ${sec('2 · New positions: set the stop-loss', 'A buy order filled today. Place a stop-loss order 15% below the fill price straight away.', filled)}
    ${sec(`3 · Keep protecting ${o.protect.length} open position${o.protect.length === 1 ? '' : 's'}`, 'Keep a stop-loss order at the hard stop. After each close, if the close is below the trailing exit line, sell at the next open.', prot)}
    <div class="card"><h3>4 · Buy-stop orders ${full ? '(all slots full: do not place)' : `for ${o.free_slots} free slot${o.free_slots > 1 ? 's' : ''}`}</h3>
      <div class="sub">${full ? `All ${D.summary.slots} slots are in use, so the rules say no new trades. This list shows what would be bought if a slot frees up; it is sorted by how close each stock is.` :
      `Place a GTT / stop-limit buy order for each stock (trigger and limit as shown). The first ${o.free_slots} to fill take the free slots; then cancel the rest. Only stocks within 20% of their level are listed.`}</div>
      ${o.crowding_30d >= 8 ? `<p>${flagChip('crowded market', '')} ${o.crowding_30d} IPO breakouts in the last 30 days. In 2024–26 crowded periods did worse; this is logged, not a rule.</p>` : ''}
      <div style="${full ? 'opacity:.6' : ''}">${buyTbl}</div></div>` + footer();
};
PAGES.today.after = () => {
  const i = $('#cap'); if (i) i.onchange = () => { const v = +i.value; if (v > 0) { ST.capital = v; localStorage.setItem('capital', v); render(); } };
};

/* ------------------------------------------------------------------ Positions */
PAGES.positions = () => {
  const P = D.positions.positions;
  if (!P.length) return head('Open positions', '') + '<div class="empty">No open positions right now.</div>' + footer();
  const tv = sum(P.map(p => p.value));
  let h = head('Open positions', `${P.length} of ${D.summary.slots} slots in use · ${inr(tv)} invested in the model portfolio (${pct(tv / D.positions.equity * 100, 0, false)} of it).`,
    `<b>How to read the charts</b>Candles show each day's price (blue = closed higher than it opened, red = lower). The dashed gray line is the <b>level</b> (the high of days 1–3). The blue line is the price we bought at. The red line is the <b>15% stop</b>. The orange step line is the <b>trailing exit line</b>: 15% below the highest close since buying. It only ever moves up. A close below it means sell.`);
  h += chartCard('pos-room', 'How much room each position has', 'Distance from the last close down to the exit line (whichever of stop or trail is higher)', { cls: 'short' });
  for (const p of P) {
    h += `<div class="card"><div class="pos-head"><span class="big">${esc(p.name)}</span><span class="muted">${esc(tick(p.symbol))} · listed ${dt(p.listed)}</span>
      <span class="big">${pct(p.gain)}</span></div>
      <div class="facts"><span>Bought <b>${dt(p.entry)}</b> at <b>${px(p.entry_px)}</b></span><span>Last close <b>${px(p.last)}</b></span>
      <span>Held <b>${p.days_held}</b> sessions</span><span>Highest close <b>${px(p.highest_close)}</b></span>
      <span>Exit line <b>${px(p.exit_line)}</b> (${p.exit_rule})</span><span>Room <b>${pct(p.room_pct)}</b></span><span>Weight <b>${pct(p.pct_equity, 1, false)}</b> of portfolio</span></div>
      <div class="chart-head"><div></div><div class="chart-tools"><button class="btn" data-tbl="pc-${esc(tick(p.symbol))}">Table</button></div></div>
      <div id="card-pc-${esc(tick(p.symbol))}"><div class="chart" id="pc-${esc(tick(p.symbol))}"></div><div class="chart-table" id="pc-${esc(tick(p.symbol))}-tbl"></div></div></div>`;
  }
  return h + footer();
};
PAGES.positions.after = () => {
  const P = D.positions.positions;
  const s = [...P].sort((a, b) => a.room_pct - b.room_pct);
  draw('pos-room', [{ type: 'bar', orientation: 'h', y: s.map(p => p.name), x: s.map(p => p.room_pct), marker: { color: css('--c1') }, text: s.map(p => pct(p.room_pct)), textposition: 'outside', textfont: { color: css('--ink') }, cliponaxis: false, hovertemplate: '%{y}: %{x:.1f}% above its exit line<extra></extra>' }],
    { xaxis: { title: { text: 'Room before the exit triggers (%)' }, ticksuffix: '%', showgrid: true }, yaxis: { automargin: true }, margin: { l: 10, r: 50 } },
    { cols: [{ k: 'name', label: 'Stock', l: 1 }, { k: 'exit_line', label: 'Exit line', f: px }, { k: 'last', label: 'Last', f: px }, { k: 'room_pct', label: 'Room', f: v => pct(v) }], rows: s });
  for (const p of P) {
    const ch = p.chart, ed = ch.d.slice(p.entry_idx);
    const pad = ch.d[Math.max(0, p.entry_idx - 40)];
    candles('pc-' + tick(p.symbol), ch, [
      { name: 'Level (days 1–3 high)', v: p.level, c: '--ink2', dash: 'dash' },
      { name: 'Bought at', x: ed, y: ed.map(() => p.entry_px), c: '--c1', dash: 'dot' },
      { name: '15% stop', x: ed, y: ed.map(() => p.hard_stop), c: '--c8' },
      { name: 'Trailing exit line', x: ed, y: p.trail_line, c: '--c2', shape: 'hv' },
    ], [{ name: 'Entry', x: p.entry, y: p.entry_px, symbol: 'triangle-up', c: '--c1' }], { range: [pad, ch.d[ch.d.length - 1]] });
  }
};

/* ------------------------------------------------------------------ Watchlist */
PAGES.watchlist = () => {
  const W = D.watchlist.items;
  const near = W.filter(w => w.distance_pct > -10).length;
  return head('Watchlist', `${W.length} recent IPOs have a level set but have not broken out yet. ${near} are within 10% of their level.`,
    `<b>What is on this list</b>Every mainboard IPO from its 4th to its 180th trading session that has never traded above its level (the high of its first 3 days). If it does, the rules buy it, provided a slot is free. After 180 sessions without a breakout it drops off for good. Click a row to see its chart.`) +
    `<div class="split">${chartCard('wl-dist', 'Closest to breaking out', 'Last close vs the level. 0% means it is right at the level; the 25 closest are shown', { cls: 'tall' })}
     <div class="card"><h3 id="wl-title">Chart</h3><div class="sub" id="wl-sub">Select a stock from the table below.</div>
       <div class="chart" id="wl-chart"></div><div class="chart-table" id="wl-chart-tbl"></div></div></div>
     <div class="card"><h3>All watchlist stocks</h3><div class="sub">Sizes are for the model portfolio. Click a column to sort, a row to chart it.</div><div class="scroll-y" id="wl-table"></div></div>` + footer();
};
PAGES.watchlist.after = () => {
  const W = D.watchlist.items, top = W.slice(0, 25).reverse();
  draw('wl-dist', [{ type: 'bar', orientation: 'h', y: top.map(w => w.name), x: top.map(w => w.distance_pct), marker: { color: css('--c1') }, customdata: top.map(w => [px(w.last), px(w.level)]),
    hovertemplate: '%{y}<br>close %{customdata[0]} vs level %{customdata[1]}<br>%{x:.1f}%<extra></extra>' }],
  { xaxis: { title: { text: 'Distance below the level (%)' }, ticksuffix: '%', showgrid: true, zeroline: true }, yaxis: { automargin: true, tickfont: { size: 11.5 } }, margin: { l: 10 } },
  { cols: [{ k: 'name', label: 'Stock', l: 1 }, { k: 'level', label: 'Level', f: px }, { k: 'last', label: 'Last', f: px }, { k: 'distance_pct', label: 'Distance', f: v => pct(v) }], rows: [...top].reverse() });
  const show = sym => {
    const w = W.find(x => x.symbol === sym); if (!w) return; ST.wlSel = sym;
    $('#wl-title').textContent = w.name;
    $('#wl-sub').innerHTML = `Listed ${dt(w.listed)} · session ${w.sessions} of 180 · level ${px(w.level)} · buy trigger ${px(w.trigger)} · last ${px(w.last)} (${pct(w.distance_pct)})`;
    candles('wl-chart', w.chart, [{ name: 'Level (days 1–3 high)', v: w.level, c: '--ink2', dash: 'dash' }, { name: 'Buy trigger', v: w.trigger, c: '--c1', dash: 'dot' }]);
    renderT();
  };
  const renderT = () => mountTable($('#wl-table'), [
    { k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) + (r.flag_discount ? ' ' + flagChip('discount', 'Listed >10% below issue price') : '') },
    { k: 'listed', label: 'Listed', f: dt, l: 1 }, { k: 'sessions', label: 'Session' }, { k: 'level', label: 'Level', f: px }, { k: 'trigger', label: 'Trigger', f: px },
    { k: 'last', label: 'Last', f: px }, { k: 'distance_pct', label: 'Distance', f: v => pct(v) },
    { k: 'atr_pct', label: 'Daily swing', f: v => pct(v, 1, false), title: 'Average daily range (ATR 14) as % of price' },
    { k: 'vol_size_pct', label: 'Size', f: v => pct(v, 1, false) }, { k: 'listing_open_vs_issue', label: 'Listing vs issue', f: v => pct(v) },
  ], W, { id: 'wl', click: true, sel: ST.wlSel, onClick: show });
  renderT();
  show(ST.wlSel && W.find(w => w.symbol === ST.wlSel) ? ST.wlSel : W[0]?.symbol);
};

/* ------------------------------------------------------------------ Pipeline */
PAGES.pipeline = () => {
  const P = D.pipeline;
  return head('IPO pipeline', 'Where every new stock is in its journey, from the IPO calendar to the watchlist.',
    `<b>Where the names come from</b>Upcoming IPOs come from the IPO-predictor dashboard's database (ipo-cloud). After listing, each name is matched to its NSE symbol using NSE's own list of securities, and prices come from NSE's daily bhavcopy (with Yahoo Finance as backup). GMP and subscription are shown for information only: tests found they do <b>not</b> predict which breakouts work (<a href="#research">research log</a>).`) +
    `<div class="flow">
      <div class="node"><b>1 · Upcoming</b>IPO is open or announced. Nothing to do.</div><div class="arrow">→</div>
      <div class="node"><b>2 · Listed, days 1–3</b>The level is forming: the highest price of the first 3 sessions.</div><div class="arrow">→</div>
      <div class="node"><b>3 · Watchlist</b>Days 4–180: a buy-stop sits one tick above the level.</div><div class="arrow">→</div>
      <div class="node"><b>4 · Breakout</b>Price trades above the level: bought if a slot is free, skipped if not.</div><div class="arrow">→</div>
      <div class="node"><b>5 · Exit</b>15% stop or 15% trailing exit. One trade per IPO, ever.</div></div>
    <div class="card"><h3>Upcoming mainboard IPOs</h3><div class="sub">${P.upcoming.length} on the calendar. Listing dates can shift by a day or two.</div><div id="pl-up"></div></div>
    <div class="card"><h3>Listed in the last 45 days</h3><div class="sub">The level is set after the 3rd session; from the 4th session the stock can be bought.</div><div id="pl-recent"></div></div>
    <div class="grid g2">
      <div class="card"><h3>Added automatically</h3><div class="sub">New listings the daily job found and added (from the calendar + NSE list).</div><div id="pl-live"></div></div>
      <div class="card"><h3>Needs a human look</h3><div class="sub">New NSE mainboard symbols that are not on the IPO calendar (e.g. demergers, relistings, transfers from SME). They are never added automatically.</div><div id="pl-rev"></div></div>
    </div>` + footer();
};
PAGES.pipeline.after = () => {
  const P = D.pipeline;
  mountTable($('#pl-up'), [{ k: 'name', label: 'Company', l: 1 }, { k: 'open_date', label: 'Bidding', l: 1, f: (v, r) => v ? `${dts(v)} – ${dts(r.close_date)}` : '–' },
    { k: 'listing_date', label: 'Listing', l: 1, f: dt }, { k: 'issue_price', label: 'Issue price', f: px }, { k: 'size_cr', label: 'Size', f: v => v ? '₹' + num(v, 0) + ' Cr' : '–' },
    { k: 'gmp_pct', label: 'GMP', f: v => pct(v, 0), title: 'Grey-market premium: information only' }, { k: 'subscription_x', label: 'Subscribed', f: v => v ? num(v, 1) + '×' : '–' }], P.upcoming, { id: 'up' });
  const stage = r => r.broke_out ? 'Broke out' : r.sessions < 3 ? `Level forming (day ${r.sessions} of 3)` : 'On watchlist';
  mountTable($('#pl-recent'), [{ k: 'name', label: 'Company', l: 1, f: (v, r) => name(r) }, { k: 'listed', label: 'Listed', l: 1, f: dt }, { k: 'sessions', label: 'Sessions' },
    { k: 'level', label: 'Level', f: (v, r) => r.sessions >= 3 ? px(v) : 'forming' }, { k: 'last', label: 'Last close', f: px },
    { k: 'stage', label: 'Stage', l: 1, f: (v, r) => stage(r) }], P.recent, { id: 'rec' });
  mountTable($('#pl-live'), [{ k: 'name', label: 'Company', l: 1 }, { k: 'symbol', label: 'Symbol', l: 1, f: tick }, { k: 'listed', label: 'Listed', l: 1, f: dt }, { k: 'status', label: 'Status', l: 1 }], P.live_listings);
  $('#pl-rev').innerHTML = P.review.length ? tableHTML([{ k: 'symbol', label: 'Symbol', l: 1 }, { k: 'name', label: 'Company', l: 1 }, { k: 'listed', label: 'Listed', l: 1, f: dt }, { k: 'series', label: 'Series' }], P.review)
    : '<div class="empty">Nothing to review.</div>';
};

/* ------------------------------------------------------------------ Performance */
PAGES.performance = () => {
  const s = D.summary;
  const brow = BENCH_ORDER.map(k => ({ name: k, ...s.bench[k] }));
  return head('Performance', `₹10 lakh on ${dt(s.start)} became ${inr(s.final)} by ${dt(s.as_of)}: ${pct(s.total_return, 0)} in total.`,
    `<b>What "backtest" means here</b>Before ${dt(D.meta.live_start)} the numbers are a simulation: the same rules applied to past prices, including 0.25% costs on each buy and sell. From ${dt(D.meta.live_start)} the model keeps running on new data each day (see the <a href="#scorecard">live scorecard</a>).`) +
    `<div class="kpis">${kpi('CAGR', pct(s.cagr, 1, false), 'average yearly growth')}${kpi('Max drawdown', pct(s.maxdd, 1), 'worst fall from a peak')}
      ${kpi('Sharpe ratio', num(s.sharpe, 2), 'return per unit of risk')}${kpi('Calmar ratio', num(s.calmar, 2), 'CAGR ÷ max drawdown')}
      ${kpi('Volatility', pct(s.vol, 1, false), 'yearly, of daily returns')}${kpi('Avg money invested', pct(s.avg_invested, 0, false), 'the rest is in cash')}</div>
    ${chartCard('pf-eq', 'Growth of ₹10 lakh vs Indian indices', 'All five start at ₹10 lakh. The dashed line marks where the confirmation period (data the rules never saw while being chosen) begins.', { cls: 'tall', tools: `<span class="seg"><button data-scale="log" class="${ST.eqScale === 'log' ? 'on' : ''}">Log</button><button data-scale="linear" class="${ST.eqScale === 'linear' ? 'on' : ''}">Linear</button></span>` })}
    <div class="grid g2">${chartCard('pf-dd', 'Drawdown: how far below the previous peak', 'The deeper and longer the dips, the harder a strategy is to stick with')}
      ${chartCard('pf-yr', 'Return by calendar year', 'NEW-B vs the Nifty 500')}</div>
    ${chartCard('pf-heat', 'Monthly returns', 'Each cell is one month. Blue = gain, red = loss, gray = flat. Hover for the exact value.', { cls: 'tall' })}
    <div class="grid g2">${chartCard('pf-roll', 'Rolling 12-month return', 'What you would have made over the previous year, on any given day')}
      ${chartCard('pf-inv', 'Share of money invested', 'With only 6 slots, part of the money often sits in cash waiting for breakouts')}</div>
    <div class="grid g2"><div class="card"><h3>Selection vs confirmation period</h3><div class="sub">The rules were chosen on 2018–23 only. 2024–26 is the honest check.</div>
      ${tableHTML([{ k: 'p', label: 'Period', l: 1 }, { k: 'c', label: 'CAGR', f: v => pct(v, 1, false) }, { k: 'd', label: 'Max drawdown', f: v => pct(v, 1) }],
        [{ p: '2018–2023 (selection)', c: s.cagr_18_23, d: s.dd_18_23 }, { p: '2024–2026 (confirmation)', c: s.cagr_24_26, d: s.dd_24_26 }, { p: 'Whole period', c: s.cagr, d: s.maxdd }])}</div>
      <div class="card"><h3>Against the market</h3><div class="sub">Same start date and ₹10 lakh, buying and holding each index</div>
      ${tableHTML([{ k: 'name', label: '', l: 1, f: v => v }, { k: 'final', label: 'Value now', f: inr }, { k: 'cagr', label: 'CAGR', f: v => pct(v, 1, false) }, { k: 'maxdd', label: 'Max drawdown', f: v => pct(v, 1) }, { k: 'worst_year', label: 'Worst year', f: v => pct(v, 1) }],
        [{ name: '<b>NEW-B strategy</b>', final: s.final, cagr: s.cagr, maxdd: s.maxdd, worst_year: s.worst_year }, ...brow])}</div></div>
    <div class="card"><h3>Year by year</h3><div class="sub">Trades are counted in the year they closed</div><div id="pf-ytbl"></div></div>` + footer();
};
PAGES.performance.after = () => {
  const e = D.equity, Y = D.returns;
  const series = [['NEW-B strategy', e.strategy], ...BENCH_ORDER.map(k => [k, e.bench[k]])];
  const shapes = [{ type: 'line', x0: e.split, x1: e.split, y0: 0, y1: 1, yref: 'paper', line: { color: css('--ink2'), width: 1, dash: 'dash' } }];
  const ann = [{ x: e.split, y: 1, yref: 'paper', text: 'confirmation period →', showarrow: false, xanchor: 'left', yanchor: 'top', font: { size: 11.5, color: css('--ink2') } }];
  draw('pf-eq', series.map(([n, y]) => ({ x: e.dates, y, name: n, type: 'scatter', mode: 'lines', line: { color: css(SERIES_C[n]), width: 2 }, customdata: y.map(inr), hovertemplate: `${n}: %{customdata}<extra></extra>` })),
    { showlegend: true, hovermode: 'x unified', yaxis: ST.eqScale === 'log' ? moneyLogAxis(series.map(x => x[1])) : moneyLinAxis(series.map(x => x[1])), shapes, annotations: ann, margin: { t: 30 } },
    { cols: [{ k: 'y', label: 'Year end', l: 1 }, ...series.map(([n], i) => ({ k: 'v' + i, label: n, f: inr }))], rows: yearEnds(e.dates, series.map(s => s[1])).map(r => Object.fromEntries([['y', r.y], ...r.v.map((v, i) => ['v' + i, v])])) });
  $$('[data-scale]').forEach(b => b.onclick = () => { ST.eqScale = b.dataset.scale; render(); });
  const nb = e.bench['Nifty 500']; let pk = -Infinity; const ndd = nb.map(v => { if (v == null) return null; pk = Math.max(pk, v); return (v / pk - 1) * 100; });
  draw('pf-dd', [
    { x: e.dates, y: e.drawdown, name: 'NEW-B strategy', type: 'scatter', mode: 'lines', line: { color: css('--c1'), width: 2 }, hovertemplate: 'NEW-B: %{y:.1f}%<extra></extra>' },
    { x: e.dates, y: ndd, name: 'Nifty 500', type: 'scatter', mode: 'lines', line: { color: css('--c3'), width: 2 }, hovertemplate: 'Nifty 500: %{y:.1f}%<extra></extra>' }],
  { showlegend: true, hovermode: 'x unified', yaxis: { ticksuffix: '%' }, margin: { t: 30 } },
  { cols: [{ k: 'y', label: 'Year', l: 1 }, { k: 'a', label: 'NEW-B worst', f: v => pct(v, 1) }, { k: 'b', label: 'Nifty 500 worst', f: v => pct(v, 1) }],
    rows: Y.years.map(y => ({ y, a: Math.min(...e.drawdown.filter((_, i) => +e.dates[i].slice(0, 4) === y)), b: Math.min(...ndd.filter((v, i) => v != null && +e.dates[i].slice(0, 4) === y)) })) });
  const yl = Y.yearly.map(r => String(r.year) + (r.year === +D.meta.as_of.slice(0, 4) ? ' (YTD)' : ''));
  draw('pf-yr', [
    { type: 'bar', name: 'NEW-B strategy', x: yl, y: Y.yearly.map(r => r.ret), marker: { color: css('--c1') }, hovertemplate: 'NEW-B %{x}: %{y:.1f}%<extra></extra>', text: Y.yearly.map(r => pct(r.ret, 0)), textposition: 'outside', textfont: { color: css('--ink'), size: 11 }, cliponaxis: false },
    { type: 'bar', name: 'Nifty 500', x: yl, y: Y.yearly.map(r => r.bench['Nifty 500']), marker: { color: css('--c3') }, hovertemplate: 'Nifty 500 %{x}: %{y:.1f}%<extra></extra>' }],
  { showlegend: true, barmode: 'group', bargap: 0.25, bargroupgap: 0.08, yaxis: { ticksuffix: '%' }, xaxis: { type: 'category' }, margin: { t: 34 } },
  { cols: [{ k: 'y', label: 'Year', l: 1 }, { k: 'a', label: 'NEW-B', f: v => pct(v, 1) }, ...BENCH_ORDER.map((k, i) => ({ k: 'b' + i, label: k, f: v => pct(v, 1) }))],
    rows: Y.yearly.map((r, j) => ({ y: yl[j], a: r.ret, ...Object.fromEntries(BENCH_ORDER.map((k, i) => ['b' + i, r.bench[k]])) })) });
  const z = Y.monthly, txt = z.map(r => r.map(v => v == null ? '' : (v > 0 ? '+' : '') + v.toFixed(1)));
  draw('pf-heat', [{ type: 'heatmap', z, x: MON, y: Y.years.map(String), zmid: 0, zmin: -15, zmax: 15, xgap: 2, ygap: 2,
    colorscale: [[0, css('--neg')], [0.5, css('--mid')], [1, css('--pos')]], text: txt, texttemplate: '%{text}', textfont: { size: 11.5 },
    hovertemplate: '%{x} %{y}: %{z:.1f}%<extra></extra>', colorbar: { ticksuffix: '%', thickness: 10, outlinewidth: 0, tickfont: { color: css('--ink2') } } }],
  { xaxis: { side: 'top', showgrid: false }, yaxis: { autorange: 'reversed', showgrid: false, type: 'category' }, margin: { t: 30, l: 50 } },
  { cols: [{ k: 'y', label: 'Year', l: 1 }, ...MON.map((m, i) => ({ k: 'm' + i, label: m, f: v => pct(v, 1) }))], rows: Y.years.map((y, j) => ({ y, ...Object.fromEntries(z[j].map((v, i) => ['m' + i, v])) })) });
  const roll = (arr) => arr.map((v, i) => i >= 252 && arr[i - 252] ? (v / arr[i - 252] - 1) * 100 : null);
  const rs = roll(e.strategy), rb = roll(nb);
  draw('pf-roll', [
    { x: e.dates, y: rs, name: 'NEW-B strategy', type: 'scatter', mode: 'lines', line: { color: css('--c1'), width: 2 }, hovertemplate: 'NEW-B: %{y:.1f}%<extra></extra>' },
    { x: e.dates, y: rb, name: 'Nifty 500', type: 'scatter', mode: 'lines', line: { color: css('--c3'), width: 2 }, hovertemplate: 'Nifty 500: %{y:.1f}%<extra></extra>' }],
  { showlegend: true, hovermode: 'x unified', yaxis: { ticksuffix: '%', zeroline: true }, margin: { t: 30 } },
  { cols: [{ k: 'd', label: 'Date', l: 1, f: dt }, { k: 'a', label: 'NEW-B 12m', f: v => pct(v, 1) }, { k: 'b', label: 'Nifty 500 12m', f: v => pct(v, 1) }],
    rows: e.dates.map((d, i) => ({ d, a: rs[i], b: rb[i] })).filter((r, i) => r.a != null && (i === e.dates.length - 1 || e.dates[i + 1].slice(5, 7) !== r.d.slice(5, 7))).reverse() });
  draw('pf-inv', [{ x: e.dates, y: e.invested_pct, type: 'scatter', mode: 'lines', fill: 'tozeroy', line: { color: css('--c1'), width: 1.5 }, fillcolor: css('--c1') + '33', hovertemplate: '%{x|%d %b %Y}: %{y:.0f}% invested<extra></extra>' }],
    { yaxis: { ticksuffix: '%', range: [0, 105] } },
    { cols: [{ k: 'y', label: 'Year', l: 1 }, { k: 'v', label: 'Average invested', f: v => pct(v, 0, false) }], rows: Y.yearly.map(r => ({ y: r.year, v: r.invested })) });
  mountTable($('#pf-ytbl'), [{ k: 'year', label: 'Year', l: 1 }, { k: 'start', label: 'Start value', f: inr }, { k: 'end', label: 'End value', f: inr },
    { k: 'ret', label: 'Return', f: v => pct(v, 1) }, { k: 'n500', label: 'Nifty 500', f: v => pct(v, 1) }, { k: 'maxdd', label: 'Worst dip', f: v => pct(v, 1) },
    { k: 'ipos', label: 'IPOs listed' }, { k: 'trades', label: 'Trades closed' }, { k: 'win', label: 'Won', f: v => pct(v, 0, false) }, { k: 'avg_trade', label: 'Avg trade', f: v => pct(v, 1) }],
  Y.yearly.map(r => ({ ...r, n500: r.bench['Nifty 500'] })), { id: 'yt' });
};

/* ------------------------------------------------------------------ Trades */
function filteredTrades() {
  const F = ST.tradeFilter, src = F.view === 'portfolio' ? D.trades.trades : D.trades.signals;
  return src.filter(t => {
    const y = +t.entry.slice(0, 4);
    if (F.period === '1823' && (y < 2018 || y > 2023)) return false;
    if (F.period === '2426' && y < 2024) return false;
    if (F.period === 'live' && !t.live) return false;
    if (F.exit !== 'all' && t.exit_type !== F.exit) return false;
    return true;
  });
}
PAGES.trades = () => {
  const F = ST.tradeFilter, T = filteredTrades(), C = T.filter(t => t.exit_type !== 'open'), r = C.map(t => t.ret);
  const seg = (key, opts) => `<span class="seg">${opts.map(([v, l]) => `<button data-f="${key}" data-v="${v}" class="${F[key] === v ? 'on' : ''}">${l}</button>`).join('')}</span>`;
  return head('Trade history', `${D.trades.trades.length} trades taken by the model portfolio out of ${D.trades.signals.length} breakout signals. When all 6 slots were full, the signal was skipped.`,
    `<b>Two views</b><i>Portfolio trades</i> are the ones the ₹10 lakh model actually took. <i>All signals</i> includes every breakout, taken or not: this shows the rules' raw edge without the luck of which ones got a slot.`) +
    `<div class="filters"><label>Show</label>${seg('view', [['portfolio', 'Portfolio trades'], ['signals', 'All signals']])}
      <label>Period</label>${seg('period', [['all', 'All'], ['1823', '2018–23'], ['2426', '2024–26'], ['live', 'Live']])}
      <label>Exit</label><select id="tf-exit"><option value="all">All exits</option>${Object.entries(EXIT).map(([k, v]) => `<option value="${k}" ${F.exit === k ? 'selected' : ''}>${v.label}</option>`).join('')}</select></div>
    <div class="kpis">${kpi('Trades', num(T.length), `${C.length} closed`)}${kpi('Won', C.length ? pct(r.filter(x => x > 0).length / C.length * 100, 0, false) : '–', 'closed trades')}
      ${kpi('Average trade', pct(mean(r)), `median ${pct(median(r))}`)}${kpi('Best', pct(r.length ? Math.max(...r) : null, 0), '')}${kpi('Worst', pct(r.length ? Math.min(...r) : null, 1), '')}
      ${kpi('Avg days held', num(mean(C.map(t => t.hold))), 'trading sessions')}</div>
    <div class="grid g2">${chartCard('tr-hist', 'How the results are spread', 'Count of closed trades in each 10% return bucket. Most trades are small losses; a few are very large wins.')}
      ${chartCard('tr-exit', 'How trades ended', 'Share of closed trades by exit reason')}</div>
    <div class="grid g2">${chartCard('tr-scatter', 'Holding time vs result', 'Each dot is a trade. Losers end fast; big winners need months.')}
      ${F.view === 'portfolio' ? chartCard('tr-give', 'Peak gain vs final result', 'How much of its best gain each trade kept. The trailing exit gives back roughly 15–25% from the top: the price of catching big moves.') :
      chartCard('tr-year', 'Average signal result by entry year', 'Mean return of all breakout signals that closed, by year of entry')}</div>
    <div class="card"><h3>${F.view === 'portfolio' ? 'All portfolio trades' : 'All breakout signals'}</h3><div class="sub">Click a column to sort.</div><div class="scroll-y" id="tr-table"></div></div>` + footer();
};
PAGES.trades.after = () => {
  const F = ST.tradeFilter, T = filteredTrades(), C = T.filter(t => t.exit_type !== 'open');
  $$('[data-f]').forEach(b => b.onclick = () => { F[b.dataset.f] = b.dataset.v; render(); });
  $('#tf-exit').onchange = e => { F.exit = e.target.value; render(); };
  if (!C.length) { ['tr-hist', 'tr-exit', 'tr-scatter', 'tr-give', 'tr-year'].forEach(id => { const el = document.getElementById(id); if (el) el.innerHTML = '<div class="empty">No closed trades for this filter yet.</div>'; }); }
  else {
    const r = C.map(t => t.ret), bw = 10, st = Math.floor(Math.min(...r) / bw) * bw;
    const cnt = {}; r.forEach(v => { const b = Math.floor((v - st) / bw); cnt[b] = (cnt[b] || 0) + 1; });
    const nb = Math.floor((Math.max(...r) - st) / bw), xs = [], ys = [];
    for (let b = 0; b <= nb; b++) { xs.push(st + b * bw + bw / 2); ys.push(cnt[b] || 0); }
    draw('tr-hist', [{ type: 'bar', x: xs, y: ys, width: bw * 0.88, marker: { color: xs.map(x => css(x < 0 ? '--neg' : '--pos')) },
      customdata: xs.map(x => `${pct(x - bw / 2, 0)} to ${pct(x + bw / 2, 0)}`), hovertemplate: '%{customdata}: %{y} trades<extra></extra>' }],
    { xaxis: { title: { text: 'Return of the trade (%) · red = loss, blue = gain' }, ticksuffix: '%' }, yaxis: { title: { text: 'Trades' } } },
    { cols: [{ k: 'r', label: 'Return range', l: 1 }, { k: 'n', label: 'Trades' }], rows: xs.map((x, i) => ({ r: `${pct(x - bw / 2, 0)} to ${pct(x + bw / 2, 0)}`, n: ys[i] })) });
    const ks = ['trail_profit', 'trail_loss', 'stop'], n = ks.map(k => C.filter(t => t.exit_type === k).length), av = ks.map(k => mean(C.filter(t => t.exit_type === k).map(t => t.ret)));
    draw('tr-exit', [{ type: 'bar', orientation: 'h', y: ks.map(k => EXIT[k].label), x: n.map(v => v / C.length * 100), marker: { color: ks.map(k => css(EXIT[k].c)) },
      text: n.map((v, i) => `${pct(v / C.length * 100, 0, false)} · ${v} trades · avg ${pct(av[i], 1)}`), textposition: 'outside', textfont: { color: css('--ink') }, cliponaxis: false,
      hovertemplate: '%{y}: %{x:.0f}%<extra></extra>' }],
    { xaxis: { ticksuffix: '%', range: [0, Math.max(...n) / C.length * 100 * 1.9], showgrid: true }, yaxis: { autorange: 'reversed', automargin: true }, margin: { l: 10 } },
    { cols: [{ k: 'k', label: 'Exit', l: 1 }, { k: 'n', label: 'Trades' }, { k: 's', label: 'Share', f: v => pct(v, 1, false) }, { k: 'a', label: 'Avg return', f: v => pct(v, 1) }],
      rows: ks.map((k, i) => ({ k: EXIT[k].label, n: n[i], s: n[i] / C.length * 100, a: av[i] })) });
    draw('tr-scatter', ks.map(k => { const g = C.filter(t => t.exit_type === k); return { type: 'scatter', mode: 'markers', name: EXIT[k].label, x: g.map(t => t.hold), y: g.map(t => t.ret),
      marker: { size: 8, color: css(EXIT[k].c), opacity: .85, line: { color: css('--surface'), width: 1 } }, text: g.map(t => t.name), hovertemplate: '%{text}<br>%{x} days · %{y:.1f}%<extra></extra>' }; }),
    { showlegend: true, xaxis: { title: { text: 'Days held (sessions)' }, showgrid: true }, yaxis: { title: { text: 'Return' }, ticksuffix: '%' }, margin: { t: 30 } },
    { cols: [{ k: 'name', label: 'Stock', l: 1 }, { k: 'hold', label: 'Days' }, { k: 'ret', label: 'Return', f: v => pct(v, 1) }, { k: 'exit_type', label: 'Exit', l: 1, f: k => EXIT[k].label }], rows: C });
    if (F.view === 'portfolio') {
      const g = C.filter(t => t.peak_gain != null), mx = Math.max(...g.map(t => t.peak_gain));
      draw('tr-give', [
        { type: 'scatter', mode: 'lines', x: [0, mx], y: [0, mx], name: 'Kept everything', line: { color: css('--ink2'), width: 1, dash: 'dash' }, hoverinfo: 'skip' },
        { type: 'scatter', mode: 'markers', name: 'Trade', x: g.map(t => t.peak_gain), y: g.map(t => t.ret), marker: { size: 8, color: css('--c1'), line: { color: css('--surface'), width: 1 } },
          text: g.map(t => t.name), hovertemplate: '%{text}<br>best +%{x:.0f}% → ended %{y:.1f}%<extra></extra>' }],
      { showlegend: true, xaxis: { title: { text: 'Best close while held (% above entry)' }, ticksuffix: '%', showgrid: true }, yaxis: { title: { text: 'Final return' }, ticksuffix: '%' }, margin: { t: 30 } },
      { cols: [{ k: 'name', label: 'Stock', l: 1 }, { k: 'peak_gain', label: 'Best', f: v => pct(v, 1) }, { k: 'ret', label: 'Final', f: v => pct(v, 1) }], rows: g });
    } else {
      const ys2 = [...new Set(C.map(t => +t.entry.slice(0, 4)))].sort(), m = ys2.map(y => mean(C.filter(t => +t.entry.slice(0, 4) === y).map(t => t.ret)));
      draw('tr-year', [{ type: 'bar', x: ys2.map(String), y: m, marker: { color: m.map(v => css(v < 0 ? '--neg' : '--pos')) }, hovertemplate: '%{x}: %{y:.1f}% average<extra></extra>' }],
        { xaxis: { type: 'category' }, yaxis: { ticksuffix: '%' } },
        { cols: [{ k: 'y', label: 'Year', l: 1 }, { k: 'n', label: 'Signals' }, { k: 'm', label: 'Average', f: v => pct(v, 1) }], rows: ys2.map((y, i) => ({ y, n: C.filter(t => +t.entry.slice(0, 4) === y).length, m: m[i] })) });
    }
  }
  const cols = F.view === 'portfolio' ? [
    { k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) }, { k: 'entry', label: 'Bought', l: 1, f: dt }, { k: 'entry_px', label: 'Buy price', f: px },
    { k: 'exit', label: 'Sold', l: 1, f: v => v ? dt(v) : 'open' }, { k: 'exit_px', label: 'Sell price', f: px }, { k: 'hold', label: 'Days' },
    { k: 'ret', label: 'Return', f: v => pct(v, 1) }, { k: 'peak_gain', label: 'Best', f: v => pct(v, 0), title: 'Best close while held vs entry' },
    { k: 'size_pct', label: 'Size', f: v => pct(v, 1, false), title: 'Share of the portfolio at entry' }, { k: 'pnl', label: 'Profit', f: inr },
    { k: 'exit_type', label: 'Exit', l: 1, f: chipExit }]
    : [{ k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) }, { k: 'listed', label: 'Listed', l: 1, f: dt }, { k: 'entry', label: 'Breakout', l: 1, f: dt },
      { k: 'hold', label: 'Days' }, { k: 'ret', label: 'Return', f: v => pct(v, 1) }, { k: 'exit_type', label: 'Exit', l: 1, f: chipExit },
      { k: 'taken', label: 'Taken?', f: v => v ? 'Yes' : 'No (slots full)' }, { k: 'listing_open_vs_issue', label: 'Listing vs issue', f: v => pct(v, 0) },
      { k: 'breakouts_30d', label: 'Crowding', title: 'IPO breakouts in the previous 30 days' }];
  mountTable($('#tr-table'), cols, [...T].reverse(), { id: 'tr-' + F.view });
};

/* ------------------------------------------------------------------ Scorecard */
PAGES.scorecard = () => {
  const S = D.scorecard, started = S.live_signals.length > 0;
  return head('Live scorecard', `Is the strategy behaving like its backtest? Every signal from ${dt(S.live_start)} onward is new data that the rules have never seen.`,
    `<b>How to judge it</b>Do not judge by a few trades: half of them lose even when everything works. Check whether the <i>mix</i> of exits and the size of winners stay close to the backtest over 30+ trades. A big gap after that is the real warning sign.`) +
    `<div class="kpis">${kpi('Live signals', num(S.live_signals.length), `since ${dt(S.live_start)}`)}${kpi('Closed', num(S.live_closed), `${S.live_open} still open`)}
      ${kpi('Average closed trade', pct(S.live_avg), 'backtest: see Trades page')}${kpi('Big winners (+50%)', num(S.live_big), `backtest: ${pct(S.expected_big, 0, false)} of trades`)}</div>
    ${started ? '' : `<div class="empty" style="margin-bottom:18px">Live tracking begins on ${dt(S.live_start)}. The first breakouts will appear here automatically.</div>`}
    <div class="grid g2">${chartCard('sc-mix', 'Exit mix: live vs backtest', 'Share of closed trades by exit reason')}
      ${chartCard('sc-eq', 'Model portfolio since going live', 'Indexed to 100 on the first live day')}</div>
    <div class="card"><h3>Live signals</h3><div id="sc-tbl"></div></div>` + footer();
};
PAGES.scorecard.after = () => {
  const S = D.scorecard, ks = ['trail_profit', 'trail_loss', 'stop'], lc = Math.max(1, S.live_closed);
  draw('sc-mix', [
    { type: 'bar', name: 'Backtest', x: ks.map(k => EXIT[k].label), y: ks.map(k => S.expected[k]), marker: { color: css('--c1') }, hovertemplate: 'Backtest: %{y:.0f}%<extra></extra>' },
    { type: 'bar', name: `Live (${S.live_closed} closed)`, x: ks.map(k => EXIT[k].label), y: ks.map(k => S.live_mix[k] / lc * 100), marker: { color: css('--c2') }, hovertemplate: 'Live: %{y:.0f}%<extra></extra>' }],
  { showlegend: true, barmode: 'group', yaxis: { ticksuffix: '%' }, margin: { t: 30 } },
  { cols: [{ k: 'k', label: 'Exit', l: 1 }, { k: 'b', label: 'Backtest', f: v => pct(v, 1, false) }, { k: 'l', label: 'Live', f: v => pct(v, 1, false) }], rows: ks.map(k => ({ k: EXIT[k].label, b: S.expected[k], l: S.live_mix[k] / lc * 100 })) });
  const le = S.live_equity;
  if (le.dates.length > 1) draw('sc-eq', [{ x: le.dates, y: le.value, type: 'scatter', mode: 'lines', line: { color: css('--c1'), width: 2 }, hovertemplate: '%{x|%d %b %Y}: %{y:.1f}<extra></extra>' }], {},
    { cols: [{ k: 'd', label: 'Date', l: 1, f: dt }, { k: 'v', label: 'Index', f: v => num(v, 1) }], rows: le.dates.map((d, i) => ({ d, v: le.value[i] })).reverse() });
  else $('#sc-eq').innerHTML = '<div class="empty">Starts after the first live session.</div>';
  $('#sc-tbl').innerHTML = tableHTML([{ k: 'name', label: 'Stock', l: 1, f: (v, r) => name(r) }, { k: 'entry', label: 'Breakout', l: 1, f: dt }, { k: 'ret', label: 'Return', f: v => pct(v, 1) },
    { k: 'exit_type', label: 'Status', l: 1, f: chipExit }, { k: 'taken', label: 'Taken?', f: v => v ? 'Yes' : 'No (slots full)' },
    { k: 'flag_discount', label: 'Flags', l: 1, f: (v, r) => (v ? flagChip('discount', '') : '') + (r.flag_crowded ? flagChip('crowded', '') : '') || '–' }], [...S.live_signals].reverse());
};

/* ------------------------------------------------------------------ How it works */
PAGES.how = () => {
  const R = D.meta.rules, E = D.examples;
  const ex = (k, t) => E[k] ? `<div class="card"><h3>${t}: ${esc(E[k].name)}</h3><div class="sub">Level ${px(E[k].level)} · bought ${dt(E[k].entry)} at ${px(E[k].entry_px)} · sold ${dt(E[k].exit)} at ${px(E[k].exit_px)} · result <b>${pct(E[k].ret, 1)}</b></div>
    <div class="chart-head"><div></div><div class="chart-tools"><button class="btn" data-tbl="ex-${k}">Table</button></div></div><div id="card-ex-${k}"><div class="chart" id="ex-${k}"></div><div class="chart-table" id="ex-${k}-tbl"></div></div></div>` : '';
  return head('How it works', 'The complete rules. Nothing on this site uses judgment: the same inputs always give the same orders.') +
    `<h2>The rules</h2>
    <div class="card wrap">${tableHTML([{ k: 'a', label: 'Part', l: 1 }, { k: 'b', label: 'Rule', l: 1 }], [
      { a: 'Universe', b: 'Every Indian mainboard IPO (SME IPOs, InvITs and REITs excluded).' },
      { a: 'Level', b: `The highest price of the first ${R.base_bars} trading sessions after listing.` },
      { a: 'Entry', b: `From session ${R.base_bars + 1} to session ${R.max_entry}: a buy-stop one tick above the level. Filled at the level, or at the open if the stock opens above it.` },
      { a: 'Hard stop', b: `Sell if the price touches ${R.stop * 100}% below the buy price (stop-loss order, intraday).` },
      { a: 'Trailing exit', b: `Sell if a day closes more than ${R.trail * 100}% below the highest close since buying.` },
      { a: 'One shot', b: 'Each IPO is traded at most once. After an exit it is never bought again.' },
      { a: 'Slots', b: `At most ${R.slots} positions at a time. Signals are taken first come, first served (alphabetical if on the same day).` },
      { a: 'Size', b: `${R.base_size}% of the portfolio × (${R.ref_atr}% ÷ the stock's average daily range), kept between ${R.min_size}% and ${R.max_size}%, and never more than ${R.liquidity_cap}% of the stock's typical daily traded value.` },
      { a: 'Costs', b: `${R.cost_side}% on every buy and every sell (brokerage, STT, slippage).` }])}</div>
    <h2>Why it works (when it does)</h2>
    <div class="grid g3">
      <div class="card"><h3>New stocks have no history</h3><p class="muted">Nobody owns them at a loss yet, and many investors wait to see how they settle. Breaking above the first days' high shows that buyers are winning after the listing excitement.</p></div>
      <div class="card"><h3>Losses are small and capped</h3><p class="muted">A failed breakout costs about 15%. Half of all trades end like this, and that is fine.</p></div>
      <div class="card"><h3>Winners are allowed to run</h3><p class="muted">The trailing exit only moves up. A stock that doubles is held until it falls 15% from its best close, so a few trades of +100% to +400% pay for many small losses.</p></div>
    </div>
    <h2>Two real examples</h2>
    <div class="grid g2">${ex('winner', 'A winner')}${ex('loser', 'A loser')}</div>
    <h2>How big is each position?</h2>
    <div class="card"><p>Calm stocks get a bigger position, wild ones a smaller one, so every trade carries a similar amount of risk. With a ₹10 lakh portfolio:</p>
      ${tableHTML([{ k: 'a', label: 'Stock\'s average daily range (ATR)', l: 1 }, { k: 'b', label: 'Formula' }, { k: 'c', label: 'Size' }, { k: 'd', label: 'Amount' }], [
        { a: '2% (calm)', b: '15% × 3.92 ÷ 2', c: '29.4%', d: '₹2.94 L' }, { a: '3.92% (typical)', b: '15% × 3.92 ÷ 3.92', c: '15%', d: '₹1.50 L' },
        { a: '8% (wild)', b: '15% × 3.92 ÷ 8', c: '7.4%', d: '₹0.74 L' }, { a: '15% (very wild)', b: '15% × 3.92 ÷ 15 = 3.9% → floor', c: '5%', d: '₹0.50 L' }])}
      <p class="caption">Then a liquidity check: never buy more than 5% of the stock's median daily traded value over the last 20 sessions, so the order does not move the price.</p></div>
    <h2>The daily routine</h2>
    <div class="steps">
      <div class="step"><h3>3:30 pm · Market closes</h3><p>Prices for the day are final.</p></div>
      <div class="step"><h3>~7:30 pm · Robot runs</h3><p>GitHub Actions downloads new prices and IPOs, runs the rules and updates this site.</p></div>
      <div class="step"><h3>Evening · You check</h3><p>Open <a href="#today">Today's orders</a>. Usually there is nothing to do.</p></div>
      <div class="step"><h3>Before 9:15 am · Place orders</h3><p>Sell exits at the open, keep stop-losses in place, set buy-stops if slots are free.</p></div>
    </div>
    <h2>Common questions</h2>
    <div class="card"><dl class="gloss">
      <dt>Why not pick only the "good" IPOs using GMP, subscription or fundamentals?</dt><dd>It was tested on 36 different IPO facts. None of them separated winners from losers in both test periods. See the <a href="#research">research log</a>.</dd>
      <dt>Why do half the trades lose?</dt><dd>Many breakouts fail. The strategy accepts that, cuts them at about −15%, and waits for the few that run. A 50% win rate with winners 3× the size of losers is a strong result.</dd>
      <dt>What if I miss a trade or the price gaps past my limit?</dt><dd>Skip it. Missing some trades is expected; the <a href="#risk">risk page</a> shows that missing a random 20% of signals still leaves a healthy result on average, but with a wider range of outcomes.</dd>
      <dt>The backtest sells at the close but I sell at the next open. Does it matter?</dt><dd>Slightly: the next open can be a little better or worse. Over many trades it roughly evens out but adds noise.</dd>
      <dt>Can the rules be changed if they stop working?</dt><dd>The rules are frozen on purpose. Changing them after a few bad trades is the most common way to ruin a system. Judge them on the <a href="#scorecard">live scorecard</a> after 30+ trades.</dd>
    </dl></div>` + footer();
};
PAGES.how.after = () => {
  for (const k of ['winner', 'loser']) {
    const x = D.examples[k]; if (!x) continue;
    const ed = x.chart.d.slice(x.entry_idx, x.exit_idx + 1);
    candles('ex-' + k, x.chart, [
      { name: 'Level', v: x.level, c: '--ink2', dash: 'dash' },
      { name: '15% stop', x: ed, y: ed.map(() => x.stop), c: '--c8' },
      { name: 'Trailing exit line', x: ed, y: x.trail_line, c: '--c2', shape: 'hv' },
    ], [{ name: 'Buy', x: x.entry, y: x.entry_px, symbol: 'triangle-up', c: '--c1' }, { name: 'Sell', x: x.exit, y: x.exit_px, symbol: 'triangle-down', c: '--c8' }]);
  }
};

/* ------------------------------------------------------------------ Risk & luck */
PAGES.risk = () => {
  const R = D.risk, s = D.summary;
  const m20 = R.miss20, b = R.boot_cagr, bd = R.boot_dd;
  return head('Risk & luck', `How much of the ${pct(s.cagr, 0, false)} a year is the rules, and how much is luck? These tests answer that by breaking the backtest on purpose.`,
    `<b>The short answer</b>The rules have a real edge: almost every test still makes money. But the exact number depends heavily on which big winners happened to get one of the 6 slots. Expect <b>20–30% a year</b> live, with years that lose money, not ${pct(s.cagr, 0, false)}.`) +
    `<div class="kpis">${kpi('Missing 20% of trades', pct(median(m20), 1, false), `median CAGR · range ${pct(Math.min(...m20), 0, false)} to ${pct(Math.max(...m20), 0, false)}`)}
      ${kpi('Without the 10 best trades', pct(R.no_top10.cagr, 1, false), `CAGR · max drawdown ${pct(R.no_top10.maxdd, 1)}`)}
      ${kpi('Every signal, no slot luck', pct(R.every_signal.cagr, 1, false), 'CAGR with ~3% in every signal')}
      ${kpi('Reshuffled history (5th pct)', pct(quant(b, 0.05), 1, false), `CAGR in a bad-luck case · median ${pct(median(b), 0, false)}`)}</div>
    <div class="grid g2">
      ${chartCard('rk-miss', 'What if you miss 1 in 5 trades?', '40 simulations, each randomly skipping 20% of the signals (holidays, missed orders, gaps past the limit)', { caption: 'Every single simulation still beat the Nifty 500 by a wide margin, but the spread shows how much depends on which trades you catch.' })}
      ${chartCard('rk-conc', 'How concentrated are the profits?', 'Share of total profit earned by the best 1, 5, 10 and 20 trades', { caption: 'Above 100% means the rest of the trades together lost money. That is how trend-following works: rare big winners carry the results.' })}
    </div>
    <div class="grid g2">
      ${chartCard('rk-boot', 'Reshuffled history: yearly return', '1,000 alternative histories built by reshuffling monthly blocks of the actual daily returns')}
      ${chartCard('rk-bdd', 'Reshuffled history: worst drawdown', 'The same 1,000 histories. The real path had a mild drawdown; many alternatives are worse.')}
    </div>
    ${chartCard('rk-coh', 'Is the edge fading? Average signal by listing year', 'Mean return of every closed breakout signal, by the year the IPO listed. Bars show the mean; the table also has the median and the share of +50% winners.')}
    <div class="card"><h3>Why live results will be lower than the backtest</h3><ul class="list">
      <li><b>Slippage and gaps.</b> Real buy-stops on fast-moving new listings often fill above the level; the backtest assumes the level or the open.</li>
      <li><b>Missed trades.</b> Holidays, forgotten orders, limit prices not reached.</li>
      <li><b>Fewer IPOs.</b> 2024–26 was a record IPO boom. A quiet IPO market means fewer signals and more cash sitting idle.</li>
      <li><b>Luck of the slots.</b> With 6 slots, whether you hold the next +300% stock is largely chance.</li>
      <li><b>Taxes.</b> Short-term capital gains tax is not included in any number on this site.</li></ul></div>` + footer();
};
PAGES.risk.after = () => {
  const R = D.risk, s = D.summary;
  histogram('rk-miss', R.miss20, { binw: 2, start: 0, xlabel: 'CAGR (%)', marks: [{ x: s.cagr, label: 'actual ' + pct(s.cagr, 0, false) }, { x: s.bench['Nifty 500'].cagr, label: 'Nifty 500', dash: 'dot' }] });
  const ks = ['1', '5', '10', '20'];
  draw('rk-conc', [{ type: 'bar', x: ks.map(k => `Top ${k}`), y: ks.map(k => R.concentration[k]), marker: { color: css('--c1') }, text: ks.map(k => pct(R.concentration[k], 0, false)), textposition: 'outside', textfont: { color: css('--ink') }, cliponaxis: false, hovertemplate: '%{x} trades: %{y:.0f}% of all profit<extra></extra>' }],
    { yaxis: { ticksuffix: '%' }, xaxis: { type: 'category' }, margin: { t: 26 },
      shapes: [{ type: 'line', x0: -0.5, x1: 3.5, y0: 100, y1: 100, line: { color: css('--ink2'), width: 1, dash: 'dash' } }] },
    { cols: [{ k: 'k', label: 'Best trades', l: 1 }, { k: 'v', label: 'Share of total profit', f: v => pct(v, 1, false) }], rows: ks.map(k => ({ k: 'Top ' + k, v: R.concentration[k] })) });
  histogram('rk-boot', R.boot_cagr, { binw: 5, start: -20, xlabel: 'CAGR (%)', marks: [{ x: quant(R.boot_cagr, 0.05), label: '5th pct' }, { x: median(R.boot_cagr), label: 'median' }] });
  histogram('rk-bdd', R.boot_dd, { binw: 2.5, start: -60, xlabel: 'Worst drawdown (%)', color: '--c2', marks: [{ x: s.maxdd, label: 'actual' }, { x: quant(R.boot_dd, 0.05), label: '5th pct' }] });
  const C = R.cohorts;
  draw('rk-coh', [{ type: 'bar', x: C.map(c => String(c.year)), y: C.map(c => c.mean), marker: { color: C.map(c => css(c.mean < 0 ? '--neg' : '--pos')) }, customdata: C.map(c => [c.n, c.big]),
    hovertemplate: 'Listed %{x}: mean %{y:.1f}%<br>%{customdata[0]} signals · %{customdata[1]:.0f}% made +50%<extra></extra>' }],
  { xaxis: { type: 'category', title: { text: 'Year the IPO listed' } }, yaxis: { ticksuffix: '%', title: { text: 'Average signal return' } } },
  { cols: [{ k: 'year', label: 'Listing year', l: 1 }, { k: 'n', label: 'Signals' }, { k: 'mean', label: 'Mean', f: v => pct(v, 1) }, { k: 'median', label: 'Median', f: v => pct(v, 1) }, { k: 'big', label: '+50% winners', f: v => pct(v, 0, false) }], rows: C });
};

/* ------------------------------------------------------------------ Research */
PAGES.research = () => {
  const R = D.research, sig = D.trades.signals;
  const fl = R.flags.map(f => { const g = sig.filter(t => t[f.key] && t.exit_type !== 'open'), o = sig.filter(t => !t[f.key] && t.exit_type !== 'open');
    return { ...f, n: g.length, avg: mean(g.map(t => t.ret)), other: mean(o.map(t => t.ret)), live: sig.filter(t => t[f.key] && t.live).length }; });
  return head('Research log', 'Ideas that were tested to improve the rules, and why none of them were adopted.', `<b>The testing method</b>${esc(R.protocol)}`) +
    `<div class="card wrap">${tableHTML([{ k: 'idea', label: 'Idea', l: 1 }, { k: 'result', label: 'What happened', l: 1 }, { k: 'verdict', label: 'Verdict', l: 1, f: v => `<span class="chip">${v === 'rejected' ? '✕ rejected' : '◷ log forward'}</span>` }], R.tests)}</div>
    <div class="explain"><b>Conclusion</b>${esc(R.conclusion)}</div>
    <h2>Flags being watched (not trading rules)</h2>
    <div class="card"><div class="sub">These two looked helpful only in 2024–26. They are recorded on every new signal so they can be judged on fresh data in 12–18 months.</div>
    ${tableHTML([{ k: 'name', label: 'Flag', l: 1 }, { k: 'rule', label: 'Condition', l: 1 }, { k: 'n', label: 'Flagged signals (all time)' }, { k: 'avg', label: 'Their avg return', f: v => pct(v, 1) },
      { k: 'other', label: 'Others\' avg return', f: v => pct(v, 1) }, { k: 'live', label: 'Flagged since live' }], fl)}</div>` + footer();
};

/* ------------------------------------------------------------------ Glossary */
PAGES.glossary = () => head('Glossary', 'Every term used on this site, in plain words.') + `<div class="card"><dl class="gloss">
  <dt>IPO (Initial Public Offering)</dt><dd>When a company first sells its shares to the public. After the IPO the shares list and start trading on NSE/BSE.</dd>
  <dt>Mainboard vs SME</dt><dd>Mainboard IPOs are larger companies on the main exchange. SME IPOs are small companies traded in fixed lots; they behave differently and are excluded.</dd>
  <dt>Listing day / session</dt><dd>The first day the stock trades. A <i>session</i> is one trading day.</dd>
  <dt>Level</dt><dd>The highest price the stock reached in its first 3 sessions. A breakout above it triggers the buy.</dd>
  <dt>Breakout</dt><dd>The moment the price trades above the level.</dd>
  <dt>Buy-stop / GTT order</dt><dd>An order that waits and buys only if the price rises to the trigger. GTT (Good Till Triggered) orders stay active for up to a year at most Indian brokers.</dd>
  <dt>Trigger and limit</dt><dd>The trigger activates the order; the limit is the most you will pay. Here the limit is 2% above the trigger, so a big gap-up is not chased.</dd>
  <dt>Hard stop (15% stop)</dt><dd>A stop-loss order 15% below the buy price. It sells automatically during the day if the price touches it.</dd>
  <dt>Trailing exit line</dt><dd>15% below the highest closing price since buying. It moves up as the stock rises and never moves down. A close below it means sell.</dd>
  <dt>Slot</dt><dd>One of the 6 places for an open position. When all 6 are used, new breakouts are skipped.</dd>
  <dt>ATR (Average True Range)</dt><dd>The average size of a stock's daily move over 14 days, as % of its price. Used to size positions: higher ATR = smaller position.</dd>
  <dt>CAGR</dt><dd>Compound Annual Growth Rate: the steady yearly return that would turn the starting amount into the ending amount.</dd>
  <dt>Drawdown / max drawdown</dt><dd>How far the portfolio is below its previous highest value. The max drawdown is the worst such fall.</dd>
  <dt>Sharpe ratio</dt><dd>Return above a 6% risk-free rate, divided by volatility. Above 1 is good; above 2 is rare.</dd>
  <dt>Calmar ratio</dt><dd>CAGR divided by the max drawdown. How much return you get per unit of the worst pain.</dd>
  <dt>Backtest</dt><dd>Running the rules on past prices as if they had been followed. It shows what <i>would</i> have happened, not what will.</dd>
  <dt>Selection vs confirmation period</dt><dd>The rules were chosen using 2018–23 data only. 2024–26 was kept aside to check them honestly. Ideas that only work in one period are not trusted.</dd>
  <dt>Signal vs trade</dt><dd>A signal is any breakout. It becomes a trade only if a slot is free.</dd>
  <dt>GMP (Grey Market Premium)</dt><dd>An unofficial price for IPO shares before listing. Shown for information; it did not help predict breakouts.</dd>
  <dt>QIB / NII / retail subscription</dt><dd>How many times each investor category (institutions, high-net-worth, small investors) over-applied for the IPO.</dd>
  <dt>Bhavcopy</dt><dd>The official end-of-day price file NSE publishes for every stock. This site uses it for the latest prices.</dd>
  <dt>Bootstrap / reshuffled history</dt><dd>Making many alternative histories by shuffling blocks of real returns, to see how lucky the actual path was.</dd>
</dl></div>` + footer();

/* ------------------------------------------------------------------ System */
PAGES.system = () => {
  const M = D.meta, src = M.sources || {};
  const stat = v => v === 'live' || /^\d{4}-/.test(v || '') ? '<span class="chip"><i style="background:var(--good)"></i>OK</span>'
    : v === 'cached' || v === 'partial' ? '<span class="chip"><i style="background:var(--warn)"></i>Fallback</span>' : `<span class="chip"><i style="background:var(--crit)"></i>${esc(v || 'unknown')}</span>`;
  return head('Data & automation', 'How this site updates itself every trading day, and the health of the last run.') +
    `<div class="flow">
      <div class="node"><b>GitHub Actions</b>A scheduled job starts at ~7:30 pm IST, Monday to Friday.</div><div class="arrow">→</div>
      <div class="node"><b>IPO calendar</b>ipo-cloud database: upcoming and recent mainboard IPOs.</div><div class="arrow">→</div>
      <div class="node"><b>NSE data</b>Official symbol list + daily bhavcopy prices (Yahoo as backup).</div><div class="arrow">→</div>
      <div class="node"><b>Frozen rules</b>The NEW-B engine re-runs the whole history from 2018.</div><div class="arrow">→</div>
      <div class="node"><b>This website</b>JSON files are committed and GitHub Pages republishes the site.</div></div>
    <div class="kpis">${kpi('Data as of', dt(M.as_of), 'last completed session')}${kpi('Built', esc(M.built_at), '')}${kpi('IPOs tracked', num(M.universe), 'mainboard, since 2017')}${kpi('Breakout signals', num(M.signals), 'since 2018')}</div>
    <div class="grid g2"><div class="card"><h3>Data sources (last run)</h3>${tableHTML([{ k: 'a', label: 'Source', l: 1 }, { k: 'b', label: 'Status', l: 1 }, { k: 'c', label: 'Detail', l: 1 }], [
      { a: 'IPO calendar (ipo-cloud)', b: stat(src.calendar), c: esc(src.calendar || '') },
      { a: 'NSE list of securities', b: stat(src.nse), c: esc(src.nse || '') },
      { a: 'NSE bhavcopy', b: stat(src.nse_bhavcopy), c: 'latest file: ' + esc(src.nse_bhavcopy || '–') },
      { a: 'Yahoo Finance prices', b: stat(src.prices), c: M.price_failures?.length ? 'failed: ' + esc(M.price_failures.join(', ')) : 'all downloaded' }])}
      ${M.stale?.length ? `<p class="caption">Prices older than the last session for: ${esc(M.stale.join(', '))}. Usually Yahoo catching up; check if it persists.</p>` : ''}</div>
    <div class="card wrap"><h3>Run log</h3><div class="scroll-y" style="max-height:340px">${tableHTML([{ k: 'level', label: '', l: 1, f: v => v === 'ok' ? '✓' : v === 'warn' ? '⚠' : '✕' }, { k: 'msg', label: 'Message', l: 1 }], M.log || [])}</div></div></div>
    <div class="card"><h3>Files</h3><ul class="list">
      <li><code>engine/new_b_engine.py</code>: the frozen rules and portfolio simulator.</li>
      <li><code>engine/daily_run.py</code>: the daily job (data update + JSON for this site). Run with <code>--full</code> weekly to refresh the risk statistics.</li>
      <li><code>.github/workflows/daily.yml</code>: the schedule.</li>
      <li><code>data/manifests/live_listings.csv</code>: IPOs added automatically since going live.</li></ul></div>` + footer();
};

/* ================================================================== router */
function render() {
  const page = (location.hash.slice(1) || 'overview').split('?')[0], fn = PAGES[page] || PAGES.overview;
  $$('.sidebar a').forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + (PAGES[page] ? page : 'overview')));
  const app = $('#app');
  try { app.innerHTML = fn(); if (fn.after) fn.after(); }
  catch (e) { console.error(e); app.innerHTML = `<div class="empty">This page could not be drawn: ${esc(e.message)}</div>`; }
  document.title = ($('h1', app)?.textContent || 'NEW-B') + ' · NEW-B';
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-tbl]');
  if (b) {
    const card = document.getElementById('card-' + b.dataset.tbl); if (!card) return;
    const on = card.classList.toggle('show-table'); b.classList.toggle('on', on); b.textContent = on ? 'Chart' : 'Table';
    if (!on && window.Plotly) Plotly.Plots.resize(document.getElementById(b.dataset.tbl));
  }
  if (e.target.closest('.sidebar a')) $('#sidebar').classList.remove('open');
});
window.addEventListener('hashchange', () => { render(); window.scrollTo(0, 0); });

async function boot() {
  $('#themeBtn').onclick = () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; document.documentElement.dataset.theme = t; localStorage.setItem('theme', t); render(); };
  $('#menuBtn').onclick = () => $('#sidebar').classList.toggle('open');
  try {
    const bust = '?t=' + Date.now();
    const got = await Promise.all(FILES.map(f => fetch(`data/${f}.json${bust}`).then(r => { if (!r.ok) throw new Error(f + '.json: ' + r.status); return r.json(); })));
    FILES.forEach((f, i) => D[f] = got[i]);
  } catch (e) {
    $('#app').innerHTML = `<div class="empty">Could not load the data (${esc(e.message)}). If you opened index.html directly from disk, serve the folder instead: <code>python -m http.server -d site</code></div>`; return;
  }
  $('#updated').textContent = `Data to ${dt(D.meta.as_of)} · updated ${D.meta.built_at}`;
  render();
}
boot();
