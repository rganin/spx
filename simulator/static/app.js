/* SPX butterfly / condor replay simulator — front end */
const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));

const S = {
  days: [], date: null, total: 0, cursor: 0, bars: [],
  priorClose: null, priorAtr: null, presets: {},
  playing: false, timer: null,
  kind: 'bf', w: 10, b: 5, offset: 0, center: null, follow: true,
  mode: 'random', study: false,
  quote: null, positions: [], trades: [],
  entry: null,
};

const WINGS = [5, 10, 15, 20, 25, 30];
const PLATEAUS = [5, 10, 15, 20, 25];
const CONDOR_A = { 5: [10, 15, 20], 10: [15, 20, 25], 15: [20, 25, 30], 20: [25, 30, 35], 25: [30, 35, 40] };

/* ---------------------------------------------------------------- helpers */
const fmt = (x, d = 2) => (x === null || x === undefined || Number.isNaN(x)) ? '—' : Number(x).toFixed(d);
const fmtInt = (x) => (x === null || x === undefined) ? '—' : Math.round(x).toLocaleString();
const sig = (x, d = 2) => (x > 0 ? '+' : '') + Number(x).toFixed(d);
const nearest5 = (x) => Math.round(x / 5) * 5;
const minsToHHMM = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
const pct = (x) => (x === null || x === undefined || Number.isNaN(x)) ? '—' : (x * 100).toFixed(0) + '%';

function toast(msg, bad) {
  const t = document.createElement('div');
  t.textContent = msg;
  t.className = 'toast' + (bad ? ' bad' : '');
  document.body.appendChild(t);
  setTimeout(() => t.classList.add('show'), 10);
  setTimeout(() => { t.classList.remove('show'); setTimeout(() => t.remove(), 250); }, 2600);
}

async function api(path, opts) {
  const r = await fetch(path, opts);
  const j = await r.json();
  if (j.error) throw new Error(j.error);
  return j;
}

/* ---------------------------------------------------------------- boot */
async function boot() {
  const { days } = await api('/api/days');
  S.days = days.slice().reverse();
  renderDays();
  buildStaticControls();

  const last = S.days[0].date;
  await loadDay(last, 0);
  await loadTrades();
  window.addEventListener('resize', () => { drawChart(); drawPayoff(); });
  setInterval(() => { if (S.positions.some(p => p.status === 'open')) refreshPositions(); }, 1500);
}

/* ---------------------------------------------------------------- day list */
function renderDays() {
  const f = $('#dayFilter').value.trim();
  const list = S.days.filter(d => !f || d.date.includes(f));
  $('#dayList').innerHTML = list.map(d => `
    <div class="day-item ${d.date === S.date ? 'on' : ''}" data-date="${d.date}">
      <span class="d">${d.date}</span>
      <span class="a">${d.prior_atr ? 'ATR ' + fmt(d.prior_atr, 0) : ''}</span>
    </div>`).join('');
  $$('.day-item').forEach(el => el.onclick = () => loadDay(el.dataset.date, 0));
}

/* ---------------------------------------------------------------- controls */
function buildStaticControls() {
  $('#wingSeg').innerHTML = WINGS.map(w => `<button data-w="${w}" class="${w === S.w ? 'on' : ''}">${w}</button>`).join('');
  $$('#wingSeg button').forEach(b => b.onclick = () => {
    S.w = +b.dataset.w;
    $$('#wingSeg button').forEach(x => x.classList.toggle('on', +x.dataset.w === S.w));
    if (S.kind === 'cd' && !(CONDOR_A[S.b] || []).includes(S.w)) S.w = CONDOR_A[S.b][0];
    renderCondor();
    refreshQuote();
  });

  $('#plateauSeg').innerHTML = PLATEAUS.map(b => `<button data-b="${b}" class="${b === S.b ? 'on' : ''}">${b}</button>`).join('');
  $$('#plateauSeg button').forEach(b => b.onclick = () => {
    S.b = +b.dataset.b;
    $$('#plateauSeg button').forEach(x => x.classList.toggle('on', +x.dataset.b === S.b));
    if (!(CONDOR_A[S.b] || []).includes(S.w)) S.w = CONDOR_A[S.b][0];
    renderCondor();
    refreshQuote();
  });

  $('#kindSeg').querySelectorAll('button').forEach(b => b.onclick = () => {
    S.kind = b.dataset.kind;
    $$('#kindSeg button').forEach(x => x.classList.toggle('on', x.dataset.kind === S.kind));
    $('#wingField').classList.toggle('hidden', S.kind === 'cd');
    $('#condorField').classList.toggle('hidden', S.kind !== 'cd');
    if (S.kind === 'cd') {
      if (!PLATEAUS.includes(S.b)) S.b = 10;
      if (!(CONDOR_A[S.b] || []).includes(S.w)) S.w = CONDOR_A[S.b][0];
      markSeg('#plateauSeg', 'b', S.b);
      renderCondor();
    }
    renderCenter();
    refreshQuote();
  });

  $('#presets').innerHTML = ['13:00', '14:00', '15:00', '15:30', 'close']
    .map(t => `<button data-t="${t}">${t}</button>`).join('');
  $$('#presets button').forEach(b => b.onclick = () => {
    const t = b.dataset.t;
    if (t === 'close') return gotoBar(S.total - 1);
    const map = { '13:00': 780, '14:00': 840, '15:00': 900, '15:30': 930 };
    const idx = S.presets[String(map[t])];
    gotoBar(idx === undefined ? S.total - 1 : idx);
  });

  $('#btnPlay').onclick = () => S.playing ? pause() : play();
  $('#btnStep').onclick = () => { pause(); gotoBar(Math.min(S.cursor + 1, S.total - 1)); };
  $('#btnReset').onclick = () => { pause(); gotoBar(0); };
  $('#speed').oninput = () => {
    const ms = +$('#speed').value;
    $('#speedLabel').textContent = (420 / ms).toFixed(1) + '×';
    if (S.playing) { pause(); play(); }
  };
  $('#study').onchange = () => { S.study = $('#study').checked; renderQuote(); };
  $('#mode').onchange = () => { S.mode = $('#mode').value; refreshQuote(); };
  $('#dayFilter').oninput = renderDays;
  $('#follow').onchange = () => {
    S.follow = $('#follow').checked;
    if (!S.follow) S.center = centerNow();
    renderCenter();
    refreshQuote();
  };
  $('#center').onchange = () => {
    const v = +$('#center').value;
    if (!Number.isFinite(v)) return;
    if (S.follow) S.offset = v - nearest5(spot());
    else S.center = v;
    renderCenter();
    refreshQuote();
  };
  $$('[data-center]').forEach(b => b.onclick = () => {
    const d = +b.dataset.center;
    if (S.follow) S.offset += d;
    else S.center = (S.center === null || S.center === undefined ? centerNow() : S.center) + d;
    renderCenter();
    refreshQuote();
  });
  $('#btnBuy').onclick = buy;
  $('#btnClear').onclick = async () => {
    if (!confirm('clear the whole simulated trade log?')) return;
    await api('/api/trades', { method: 'DELETE' });
    S.positions = []; S.entry = null;
    loadTrades(); drawChart(); drawPayoff(); renderPositions();
  };

  document.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    if (e.code === 'Space') { e.preventDefault(); S.playing ? pause() : play(); }
    if (e.code === 'ArrowRight') { e.preventDefault(); pause(); gotoBar(Math.min(S.cursor + 1, S.total - 1)); }
  });

  renderCondor();
  renderCenter();
}

function renderCondor() {
  const b = S.b;
  const opts = CONDOR_A[b] || [b + 5];
  $('#condorWingSeg').innerHTML = opts.map(a => `<button data-a="${a}" class="${a === S.w ? 'on' : ''}">${a}</button>`).join('');
  $$('#condorWingSeg button').forEach(x => x.onclick = () => {
    S.w = +x.dataset.a;
    renderCondor();
    refreshQuote();
  });
}

function markSeg(sel, attr, val) {
  $$(sel + ' button').forEach(b => b.classList.toggle('on', +b.dataset[attr] === val));
}

function spot() {
  return S.bars.length ? S.bars[S.bars.length - 1].c : null;
}
function centerNow() {
  if (S.kind === 'cd') return nearest5(spot()) + S.offset;
  return nearest5(spot()) + S.offset;
}
function activeCenter() {
  if (S.follow) return nearest5(spot()) + S.offset;
  return (S.center === null || S.center === undefined) ? nearest5(spot()) + S.offset : S.center;
}
function renderCenter() {
  const c = activeCenter();
  $('#center').value = c;
  $('#center').disabled = S.follow;
  $('#centerHint').textContent = S.follow ? '(tracking price)' : '(pinned)';
  renderStrikes();
}
function renderStrikes() {
  const c = activeCenter();
  let txt;
  if (S.kind === 'bf') txt = `${c - S.w} / ${c} / ${c + S.w}`;
  else txt = `${c - S.w} / ${c - S.b} / ${c + S.b} / ${c + S.w}`;
  $('#strikes').textContent = `${S.kind === 'bf' ? 'butterfly' : 'condor'}  ${txt}`;
}

/* ---------------------------------------------------------------- day load */
async function loadDay(date, cursor) {
  pause();
  const isSwitch = S.date !== null && S.date !== date;
  if (isSwitch) {
    try { await api('/api/trades/settle_open', { method: 'POST' }); } catch (e) { /* ignore */ }
  }
  const d = await api(`/api/day?date=${date}&cursor=${cursor}`);
  const firstLoad = S.date !== date;
  S.date = date; S.total = d.total; S.presets = d.presets;
  S.priorClose = d.prior_close; S.priorAtr = d.prior_atr;
  S.cursor = d.cursor; S.bars = d.bars;
  if (firstLoad) { S.positions = []; S.entry = null; S.offset = 0; S.center = null; }

  $('#dayLabel').textContent = date;
  $('#daySub').textContent = `prior close ${fmt(d.prior_close)} · prior ATR ${fmt(d.prior_atr, 0)}`;
  $('#chartHint').textContent = 'press ▶ play, or jump with the presets below';
  renderDays();
  renderCenter();
  renderHeader();
  drawChart();
  drawPayoff();
  renderPositions();
  refreshQuote();
}

async function gotoBar(idx) {
  idx = Math.max(0, Math.min(idx, S.total - 1));
  const d = await api(`/api/day?date=${S.date}&cursor=${idx}`);
  S.cursor = d.cursor; S.bars = d.bars;
  renderHeader();
  renderCenter();
  drawChart();
  refreshQuote();
  if (d.done) settleAll();
}

function renderHeader() {
  const b = S.bars[S.bars.length - 1];
  if (!b) return;
  const chg = S.priorClose ? b.c - S.priorClose : null;
  let hi = -Infinity, lo = Infinity;
  for (const x of S.bars) { hi = Math.max(hi, x.h); lo = Math.min(lo, x.l); }
  $('#tTime').textContent = minsToHHMM(b.end);
  $('#tSpot').textContent = fmt(b.c);
  $('#tChange').textContent = chg === null ? '—' : `${sig(chg, 1)}`;
  $('#tChange').className = chg === null ? '' : (chg >= 0 ? 'pos' : 'neg');
  $('#tRange').textContent = `${fmt(hi - lo, 0)}`;
}

/* ---------------------------------------------------------------- playback */
function play() {
  if (S.cursor >= S.total - 1) return;
  $('#chartHint').classList.add('hidden');
  S.playing = true;
  $('#btnPlay').textContent = '❚❚ pause';
  $('#btnPlay').classList.add('on');
  const tick = async () => {
    if (!S.playing) return;
    if (S.cursor >= S.total - 1) { pause(); return; }
    await gotoBar(S.cursor + 1);
    if (!S.playing) return;
    S.timer = setTimeout(tick, +$('#speed').value);
  };
  tick();
}
function pause() {
  S.playing = false;
  clearTimeout(S.timer);
  $('#btnPlay').textContent = '▶ play';
  $('#btnPlay').classList.remove('on');
}

/* ---------------------------------------------------------------- quote */
let quoteToken = 0;
async function refreshQuote() {
  if (!S.date || !S.bars.length) return;
  const bar = S.bars[S.bars.length - 1];
  const c = activeCenter();
  const tok = ++quoteToken;
  const q = new URLSearchParams({
    date: S.date, minute: bar.end, kind: S.kind, center: c,
    w: S.w, b: S.kind === 'cd' ? S.b : 0, mode: S.mode,
  });
  try {
    const j = await api('/api/quote?' + q.toString());
    if (tok !== quoteToken) return;
    S.quote = j;
    renderQuote();
    drawChart();
    drawPayoff();
  } catch (e) { /* ignore transient */ }
}

function renderQuote() {
  const j = S.quote;
  if (!j) return;
  const ask = j.quote;
  $('#qAsk').textContent = ask === null ? '—' : fmt(ask);
  $('#qN').textContent = j.n;
  if (S.study) {
    $('#qFair').textContent = j.fair === null ? '—' : fmt(j.fair);
    $('#qRatio').textContent = (j.fair && ask) ? pct(ask / j.fair) : '—';
    $('#qRatio').className = (j.fair && ask / j.fair <= 0.7) ? 'pos' : '';
  } else {
    $('#qFair').textContent = 'hidden';
    $('#qRatio').textContent = '—';
    $('#qRatio').className = '';
  }
  $('#qMax').textContent = fmt(j.max_payoff, 0);
  $('#qRet').textContent = (ask && j.max_payoff) ? (j.max_payoff / ask).toFixed(2) + '×' : '—';

  const di = $('#debit');
  if (document.activeElement !== di) di.value = ask === null ? '' : ask.toFixed(2);
  $('#debitHint').textContent = ask === null ? '' : `ask ${fmt(ask)}`;
  $('#btnBuy').disabled = !ask || !S.bars.length || S.positions.some(p => p.status === 'open' && p.date === S.date);
  renderStrikes();
}

async function buy() {
  const bar = S.bars[S.bars.length - 1];
  const debit = +$('#debit').value;
  if (!(debit > 0)) { toast('enter a debit', true); return; }
  const j = S.quote;
  if (!j) return;
  try {
    const { trade } = await api('/api/trade', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        date: S.date, minute: bar.end, kind: S.kind, center: activeCenter(),
        w: S.w, b: S.kind === 'cd' ? S.b : 0, debit,
        fair: j.fair, quote: j.quote, richness: j.richness,
      }),
    });
    S.positions.push(trade);
    S.entry = trade;
    toast(`bought ${trade.kind === 'bf' ? 'butterfly' : 'condor'} for ${fmt(debit)}`);
    renderPositions();
    drawChart();
    await loadTrades();
    refreshQuote();
  } catch (e) { toast(e.message, true); }
}

async function settleAll() {
  const open = S.positions.filter(p => p.status === 'open' && p.date === S.date);
  if (!open.length) return;
  for (const p of open) {
    try {
      await api(`/api/trade/${p.id}/settle`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ date: S.date, cursor: S.cursor }),
      });
    } catch (e) { /* ignore */ }
  }
  await refreshPositions();
  await loadTrades();
  const just = S.positions.filter(p => p.date === S.date && p.status === 'settled');
  if (just.length) {
    const p = just[just.length - 1];
    toast(`settled ${fmt(p.exit_close)} → payoff ${fmt(p.payoff)}  P&L ${sig(p.pnl)}`, p.pnl < 0);
  }
  drawChart();
  refreshQuote();
}

async function refreshPositions() {
  const { trades } = await api('/api/trades');
  S.trades = trades;
  const byId = Object.fromEntries(trades.map(t => [t.id, t]));
  S.positions = S.positions.map(p => byId[p.id] || p);
  renderPositions();
}

async function loadTrades() {
  const { trades } = await api('/api/trades');
  S.trades = trades;
  renderLog();
}

/* ---------------------------------------------------------------- panels */
function structureLabel(t) {
  if (t.kind === 'bf') return `BF ${t.center - t.w}/${t.center}/${t.center + t.w}`;
  return `CD ${t.center - t.w}/${t.center - t.b}/${t.center + t.b}/${t.center + t.w}`;
}

function renderPositions() {
  const open = S.positions.filter(p => p.status === 'open');
  const recent = S.positions.filter(p => p.status === 'settled').slice(-3).reverse();
  const rows = [...open, ...recent];
  $('#positions').innerHTML = rows.map(p => {
    const st = p.status === 'open';
    const ratio = (p.fair && p.debit) ? (p.debit / p.fair) : null;
    return `<div class="poscard ${st ? 'open' : ''}">
      <div class="pc-top">
        <span class="pc-name">${structureLabel(p)}</span>
        <span class="pc-badge">${st ? 'open' : 'settled'}</span>
      </div>
      <div class="muted">${p.date} ${p.entry_time} · spot ${fmt(p.entry_spot)}</div>
      <div>paid <b>${fmt(p.debit)}</b>${p.fair ? ` · fair ${fmt(p.fair)} (${pct(ratio)})` : ''}
        · max ${fmt(p.max_payoff, 0)}</div>
      ${st ? `<div class="muted">advance to the close to settle</div>`
           : `<div>close ${fmt(p.exit_close)} · payoff <b>${fmt(p.payoff)}</b>
                · P&L <b class="${p.pnl >= 0 ? 'pos' : 'neg'}">${sig(p.pnl)}</b></div>`}
    </div>`;
  }).join('');
}

function renderLog() {
  const t = S.trades;
  const settled = t.filter(x => x.status === 'settled');
  const wins = settled.filter(x => x.pnl > 0).length;
  const pnl = settled.reduce((a, x) => a + (x.pnl || 0), 0);
  const ratios = t.filter(x => x.fair && x.debit).map(x => x.debit / x.fair);
  const avgRatio = ratios.length ? ratios.reduce((a, b) => a + b, 0) / ratios.length : null;
  $('#logSummary').innerHTML = t.length
    ? `${t.length} trades · ${settled.length} settled · win ${wins}/${settled.length || 0}
       · P&L <b class="${pnl >= 0 ? 'pos' : 'neg'}">${sig(pnl)}</b>
       · avg ask/fair ${pct(avgRatio)}`
    : 'no trades yet';

  const head = `<tr><th>#</th><th>date</th><th>time</th><th>structure</th><th>debit</th>
    <th>fair</th><th>x</th><th>payoff</th><th>P&L</th></tr>`;
  const rows = t.map(x => {
    const ratio = (x.fair && x.debit) ? x.debit / x.fair : null;
    return `<tr>
      <td>${x.id}</td><td>${x.date.slice(5)}</td><td>${x.entry_time}</td>
      <td>${structureLabel(x)}</td>
      <td>${fmt(x.debit)}</td>
      <td>${x.fair ? fmt(x.fair) : '—'}</td>
      <td>${ratio ? pct(ratio) : '—'}</td>
      <td>${x.payoff === null ? '—' : fmt(x.payoff)}</td>
      <td class="${x.pnl === null ? '' : (x.pnl >= 0 ? 'pos' : 'neg')}">${x.pnl === null ? 'open' : sig(x.pnl)}</td>
    </tr>`;
  }).join('');
  $('#logTable').innerHTML = head + rows;
}

/* ---------------------------------------------------------------- chart */
function drawChart() {
  const cv = $('#chart'), ctx = cv.getContext('2d');
  const r = cv.getBoundingClientRect();
  if (r.width < 10) return;
  const dpr = window.devicePixelRatio || 1;
  if (cv.width !== Math.round(r.width * dpr) || cv.height !== Math.round(r.height * dpr)) {
    cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const W = r.width, H = r.height;
  ctx.clearRect(0, 0, W, H);
  const bars = S.bars;
  if (!bars.length) return;

  const padL = 10, padR = 66, padT = 10, padB = 22;
  const pw = Math.max(20, W - padL - padR), ph = Math.max(20, H - padT - padB);

  let lo = Infinity, hi = -Infinity;
  for (const b of bars) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
  const c = activeCenter();
  const candHi = hi, candLo = lo;
  const span0 = Math.max(5, hi - lo);
  // include the structure only if it is not absurdly far away
  const lines = S.kind === 'bf' ? [c - S.w, c, c + S.w] : [c - S.w, c - S.b, c + S.b, c + S.w];
  for (const p of lines) {
    if (p > candHi - 1.2 * span0 && p < candLo + 1.2 * span0) { lo = Math.min(lo, p); hi = Math.max(hi, p); }
  }
  const span = Math.max(5, hi - lo);
  lo -= span * 0.08; hi += span * 0.08;

  const X = (m) => padL + ((m - 570) / (960 - 570)) * pw;
  const Y = (p) => padT + (1 - (p - lo) / (hi - lo)) * ph;

  ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, W, H);

  // grid
  const step = niceStep(hi - lo, 6);
  ctx.font = '11px ui-monospace, Menlo, monospace';
  ctx.textBaseline = 'middle';
  for (let p = Math.ceil(lo / step) * step; p <= hi; p += step) {
    const y = Y(p);
    ctx.strokeStyle = '#1b2331'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(padL, y + .5); ctx.lineTo(padL + pw, y + .5); ctx.stroke();
    ctx.fillStyle = '#63718a'; ctx.textAlign = 'left';
    ctx.fillText(p.toFixed(0), padL + pw + 8, y);
  }
  ctx.textAlign = 'center';
  for (let m = 600; m <= 960; m += 60) {
    const x = X(m);
    ctx.strokeStyle = '#161e2b';
    ctx.beginPath(); ctx.moveTo(x + .5, padT); ctx.lineTo(x + .5, padT + ph); ctx.stroke();
    ctx.fillStyle = '#63718a';
    ctx.fillText(minsToHHMM(m), x, padT + ph + 13);
  }

  ctx.save();
  ctx.beginPath(); ctx.rect(padL, padT, pw, ph); ctx.clip();

  // prior close
  if (S.priorClose) {
    ctx.setLineDash([4, 4]); ctx.strokeStyle = '#3a4658';
    const y = Y(S.priorClose);
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke();
    ctx.setLineDash([]);
  }

  // tent band
  if (S.kind === 'bf') {
    const y1 = Y(c - S.w), y2 = Y(c + S.w);
    ctx.fillStyle = 'rgba(79,140,255,0.055)';
    ctx.fillRect(padL, Math.min(y1, y2), pw, Math.abs(y2 - y1));
    ctx.strokeStyle = 'rgba(79,140,255,0.75)'; ctx.setLineDash([6, 4]); ctx.lineWidth = 1.2;
    for (const p of [c - S.w, c + S.w]) { const y = Y(p); ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke(); }
    ctx.setLineDash([]);
    ctx.strokeStyle = '#4f8cff'; ctx.lineWidth = 1.6;
    const yc = Y(c); ctx.beginPath(); ctx.moveTo(padL, yc); ctx.lineTo(padL + pw, yc); ctx.stroke();
  } else {
    const yA = Y(c - S.w), yB = Y(c + S.w), y1 = Y(c - S.b), y2 = Y(c + S.b);
    ctx.fillStyle = 'rgba(143,123,255,0.07)';
    ctx.fillRect(padL, Math.min(y1, y2), pw, Math.abs(y2 - y1));
    ctx.strokeStyle = 'rgba(143,123,255,0.8)'; ctx.setLineDash([6, 4]);
    for (const y of [yA, yB]) { ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke(); }
    ctx.setLineDash([]);
    ctx.strokeStyle = '#8f7bff'; ctx.lineWidth = 1.4;
    for (const y of [y1, y2]) { ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke(); }
  }

  // candles
  const bw = Math.max(1, X(575) - X(570) - 1.4);
  for (const b of bars) {
    const x = (X(b.minute) + X(b.end)) / 2;
    const up = b.c >= b.o;
    const col = up ? '#26a69a' : '#ef5350';
    ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x, Y(b.h)); ctx.lineTo(x, Y(b.l)); ctx.stroke();
    const yo = Y(b.o), yc = Y(b.c);
    const top = Math.min(yo, yc), hgt = Math.max(1, Math.abs(yc - yo));
    ctx.fillRect(x - bw / 2, top, bw, hgt);
  }

  // entry markers
  for (const p of S.positions.filter(p => p.date === S.date)) {
    const x = X(p.entry_minute);
    ctx.strokeStyle = 'rgba(216,169,75,0.5)'; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + ph); ctx.stroke();
    ctx.setLineDash([]);
    if (p.status === 'settled' && p.exit_close) {
      ctx.strokeStyle = 'rgba(216,169,75,0.9)'; ctx.setLineDash([2, 2]);
      const y = Y(p.exit_close);
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = '#d8a94b'; ctx.textAlign = 'left';
      ctx.fillText('close', padL + 4, y - 8);
    }
  }

  // current price
  const last = bars[bars.length - 1];
  const yLast = Y(last.c);
  ctx.strokeStyle = 'rgba(223,230,241,0.35)'; ctx.setLineDash([2, 3]);
  ctx.beginPath(); ctx.moveTo(padL, yLast); ctx.lineTo(padL + pw, yLast); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#dfe6f1';
  ctx.fillRect(padL + pw + 2, yLast - 8, 58, 16);
  ctx.fillStyle = '#0d1117'; ctx.textAlign = 'center';
  ctx.fillText(last.c.toFixed(2), padL + pw + 31, yLast);

  // now line
  const xNow = X(last.end);
  ctx.strokeStyle = 'rgba(79,140,255,0.25)';
  ctx.beginPath(); ctx.moveTo(xNow, padT); ctx.lineTo(xNow, padT + ph); ctx.stroke();
  ctx.restore();
}

function niceStep(span, target) {
  const raw = span / target;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const mult = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10;
  return mult * mag;
}

function drawPayoff() {
  const cv = $('#payoff'), ctx = cv.getContext('2d');
  const r = cv.getBoundingClientRect();
  if (r.width < 10) return;
  const dpr = window.devicePixelRatio || 1;
  if (cv.width !== Math.round(r.width * dpr) || cv.height !== Math.round(r.height * dpr)) {
    cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const W = r.width, H = r.height;
  ctx.clearRect(0, 0, W, H);
  if (!S.date || !S.bars.length) return;

  const c = activeCenter();
  const maxPay = S.kind === 'bf' ? S.w : S.w - S.b;
  const reach = S.kind === 'bf' ? S.w * 1.7 : S.w * 1.4;
  const xlo = c - reach, xhi = c + reach;
  const padL = 6, padR = 6, padT = 8, padB = 18;
  const pw = W - padL - padR, ph = H - padT - padB;
  const X = (p) => padL + (p - xlo) / (xhi - xlo) * pw;
  const Y = (v) => padT + (1 - v / Math.max(maxPay * 1.15, 0.01)) * ph;

  ctx.fillStyle = '#121823'; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = '#1f2836';
  ctx.beginPath(); ctx.moveTo(padL, Y(0) + .5); ctx.lineTo(padL + pw, Y(0) + .5); ctx.stroke();

  // payoff curve
  ctx.beginPath();
  for (let i = 0; i <= 200; i++) {
    const p = xlo + (xhi - xlo) * i / 200;
    const v = S.kind === 'bf'
      ? Math.max(0, S.w - Math.abs(p - c))
      : Math.max(0, Math.min(S.w - S.b, p - (c - S.w))) - Math.max(0, Math.min(S.w - S.b, p - (c + S.b)));
    const x = X(p), y = Y(v);
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  }
  ctx.strokeStyle = '#4f8cff'; ctx.lineWidth = 1.8; ctx.stroke();
  ctx.lineTo(X(xhi), Y(0)); ctx.lineTo(X(xlo), Y(0)); ctx.closePath();
  ctx.fillStyle = 'rgba(79,140,255,0.12)'; ctx.fill();

  // debit line
  const ask = S.quote ? S.quote.quote : null;
  if (ask) {
    ctx.strokeStyle = 'rgba(239,83,80,0.7)'; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(padL, Y(ask)); ctx.lineTo(padL + pw, Y(ask)); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = '#ef5350'; ctx.font = '10px ui-monospace, monospace'; ctx.textAlign = 'left';
    ctx.fillText('debit ' + fmt(ask), padL + 3, Y(ask) - 3);
  }

  // spots
  const sp = spot();
  const marks = [{ p: sp, col: '#dfe6f1', lab: 'now' }];
  for (const pos of S.positions.filter(p => p.date === S.date && p.status === 'settled')) {
    marks.push({ p: pos.exit_close, col: '#d8a94b', lab: 'close' });
  }
  ctx.font = '10px ui-monospace, monospace';
  for (const m of marks) {
    if (m.p === null || m.p < xlo || m.p > xhi) continue;
    const x = X(m.p);
    ctx.strokeStyle = m.col; ctx.globalAlpha = 0.55; ctx.setLineDash([2, 3]);
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + ph); ctx.stroke();
    ctx.globalAlpha = 1; ctx.setLineDash([]);
    ctx.fillStyle = m.col; ctx.textAlign = 'center';
    ctx.fillText(m.lab, x, padT + ph + 12);
  }

  ctx.fillStyle = '#63718a'; ctx.textAlign = 'left';
  ctx.fillText((xlo).toFixed(0), padL, H - 3);
  ctx.textAlign = 'right';
  ctx.fillText((xhi).toFixed(0), padL + pw, H - 3);
}

boot();
