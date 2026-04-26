'use strict';

// ── WebSocket Market Feed ──────────────────────────────────────
let marketWS   = null;
let wsCallback = null;
let tradeSide  = 'buy';
const priceStore = {};   // ticker → latest tick data

function initMarketWS(tickers, onTick) {
  if (!tickers || tickers.length === 0) return;
  wsCallback = onTick || null;

  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  marketWS    = new WebSocket(`${proto}://${location.host}/ws/market/`);

  marketWS.onopen = () => {
    marketWS.send(JSON.stringify({ action: 'subscribe', tickers }));
    updateWSIndicator(true);
  };

  marketWS.onmessage = (e) => {
    const d = JSON.parse(e.data);
    if (d.type === 'tick')             handleTick(d);
    if (d.type === 'alert_triggered')  handleAlertTriggered(d);
  };

  marketWS.onclose = () => {
    updateWSIndicator(false);
    setTimeout(() => initMarketWS(tickers, wsCallback), 3000);
  };
}

function updateWSIndicator(ok) {
  document.querySelectorAll('.market-dot, .dot-live').forEach(d => {
    d.style.background = ok ? 'var(--bull)' : 'var(--bear)';
  });
}

// ── TICK HANDLER ──────────────────────────────────────────────
function handleTick(d) {
  priceStore[d.ticker] = d;

  // 1. Ticker tape
  updateTicker(d.ticker, d.price, d.change_pct);

  // 2. Market table rows
  updateMarketRow(d);

  // 3. Watchlist
  updateWatchlistItem(d);

  // 4. Holdings row
  updateHoldingRow(d);

  // 5. Dashboard chart (if active ticker)
  if (dashChartTicker === d.ticker) pushPriceToChart(d.price);

  // 6. Detail page live price
  if (typeof DETAIL_TICKER !== 'undefined' && DETAIL_TICKER === d.ticker && wsCallback) {
    wsCallback(d);
  }
}

function updateMarketRow(d) {
  const priceEl = document.getElementById(`mkt-price-${d.ticker}`);
  const chgEl   = document.getElementById(`mkt-chg-${d.ticker}`);
  const hEl     = document.getElementById(`mkt-h-${d.ticker}`);
  const lEl     = document.getElementById(`mkt-l-${d.ticker}`);
  const vEl     = document.getElementById(`mkt-v-${d.ticker}`);
  const isUp    = d.change_pct >= 0;

  if (priceEl) {
    priceEl.textContent = formatPrice(d.price);
    flash(priceEl, isUp);
  }
  if (chgEl) {
    chgEl.innerHTML = `<span class="chg-badge ${isUp?'up':'down'}">${isUp?'▲':'▼'} ${Math.abs(d.change_pct).toFixed(2)}%</span>`;
  }
  if (hEl) hEl.textContent = '$' + d.high_24h.toFixed(4);
  if (lEl) lEl.textContent = '$' + d.low_24h.toFixed(4);
  if (vEl) vEl.textContent = d.volume.toLocaleString();
}

function updateWatchlistItem(d) {
  const el   = document.getElementById(`wl-${d.ticker}`);
  if (!el) return;
  const isUp = d.change_pct >= 0;
  el.innerHTML = `
    <div class="sym-price">${formatPrice(d.price)}</div>
    <div class="sym-chg ${isUp?'chg up':'chg down'}">${isUp?'+':''}${d.change_pct.toFixed(2)}%</div>`;
}

function updateHoldingRow(d) {
  const row = document.querySelector(`tr[data-ticker="${d.ticker}"]`);
  if (!row) return;
  const priceEl = row.querySelector('.price-cell');
  if (priceEl) { priceEl.textContent = '$' + d.price.toFixed(4); flash(priceEl, d.change_pct >= 0); }
}

function handleAlertTriggered(d) {
  showToast('🔔 Alert Triggered!', `${d.ticker}: ${d.message}`, 'triggered');
  // Remove alert row from list
  document.querySelectorAll('[id^="alert-"]').forEach(el => {
    if (el.dataset.ticker === d.ticker) el.remove();
  });
}

// ── FLASH ANIMATION ──
function flash(el, isUp) {
  el.style.transition = 'none';
  el.style.color      = isUp ? 'var(--bull)' : 'var(--bear)';
  setTimeout(() => {
    el.style.transition = 'color 1s ease';
    el.style.color      = '';
  }, 600);
}

// ── TRADE ──────────────────────────────────────────────────────
function setTradeTab(side) {
  tradeSide = side;
  document.querySelectorAll('.trade-tab').forEach(t => t.classList.remove('active'));
  const activeTab = document.querySelector(`.trade-tab.${side}`);
  if (activeTab) activeTab.classList.add('active');

  const btn = document.getElementById('tradeBtn') || document.getElementById('qtBtn');
  if (btn) {
    btn.className = `btn ${side === 'buy' ? 'btn-bull' : 'btn-bear'} w-full`;
    btn.querySelector('span') && (btn.querySelector('span').textContent = `Execute ${side.toUpperCase()}`);
  }
}

async function executeTrade(ticker) {
  const t   = ticker || (document.getElementById('qtTicker')?.value || '').toUpperCase();
  const qty = parseFloat((document.getElementById('tradeQty') || document.getElementById('qtQty'))?.value || 0);
  if (!t || !qty || qty <= 0) { showToast('Error', 'Enter a valid symbol and quantity', 'error'); return; }

  const res  = await fetch('/portfolio/trade/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': CSRF_TOKEN },
    body: JSON.stringify({ ticker: t, side: tradeSide, quantity: qty }),
  });
  const data = await res.json();
  if (data.success) {
    showToast(
      `${tradeSide.toUpperCase()} Executed ✓`,
      `${qty} × ${t} @ ${formatPrice(data.price)} = ${formatPrice(data.total)}`,
      tradeSide === 'buy' ? 'bull' : 'bear'
    );
  } else {
    showToast('Trade Failed', data.error || 'Unknown error', 'error');
  }
}

// ── ALERTS ──
async function createAlert() {
  const ticker  = (document.getElementById('alTicker')?.value || '').toUpperCase();
  const cond    = document.getElementById('alCondition')?.value;
  const target  = parseFloat(document.getElementById('alTarget')?.value || 0);
  const note    = document.getElementById('alNote')?.value || '';
  if (!ticker || !target) return;
  const res  = await fetch('/alerts/create/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': CSRF_TOKEN },
    body: JSON.stringify({ ticker, condition: cond, target_price: target, note }),
  });
  const data = await res.json();
  if (data.success) { closeModal('newAlertModal'); showToast('Alert Set ⚡', `${ticker} alert active`, 'triggered'); }
}

// ── CHART — Dashboard line chart ──────────────────────────────
let dashChart     = null;
let dashChartTicker = null;
const MAX_POINTS  = 120;

function initDashboardChart(ticker) {
  if (!ticker) return;
  dashChartTicker = ticker;
  const ctx = document.getElementById('priceChart');
  if (!ctx) return;

  dashChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: [],
      datasets: [{
        label: ticker,
        data: [],
        borderColor: '#f59e0b',
        backgroundColor: 'rgba(245,158,11,0.06)',
        borderWidth: 1.5,
        fill: true,
        tension: 0.3,
        pointRadius: 0,
        pointHoverRadius: 4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 0 },
      interaction: { intersect: false, mode: 'index' },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0e1525',
          borderColor: '#1a2640',
          borderWidth: 1,
          titleColor: '#f59e0b',
          bodyColor: '#94a3b8',
          callbacks: {
            label: ctx => ' $' + ctx.raw.toFixed(4),
          },
        },
      },
      scales: {
        x: {
          ticks: { color: '#475569', font: { size: 9, family: 'DM Mono' }, maxTicksLimit: 8 },
          grid: { color: 'rgba(255,255,255,0.04)' },
        },
        y: {
          position: 'right',
          ticks: { color: '#475569', font: { size: 9, family: 'DM Mono' }, callback: v => '$' + v.toFixed(2) },
          grid: { color: 'rgba(255,255,255,0.04)' },
        },
      },
    },
  });

  // Seed with initial fetch
  if (ticker) loadChartData(ticker);

  // Symbol switcher
  document.getElementById('chartSymbolSelect')?.addEventListener('change', function () {
    dashChartTicker = this.value;
    dashChart.data.labels = [];
    dashChart.data.datasets[0].data = [];
    dashChart.data.datasets[0].label = this.value;
    dashChart.update();
    loadChartData(this.value);
    setEl('chartTicker', this.value);
    marketWS?.send(JSON.stringify({ action: 'subscribe', tickers: [this.value] }));
  });

  setEl('chartTicker', ticker);
}

async function loadChartData(ticker) {
  try {
    const res  = await fetch(`/analytics/${ticker}/candles/?interval=1m&limit=80`);
    const data = await res.json();
    if (!dashChart || !data.candles) return;
    dashChart.data.labels   = data.candles.map(c => new Date(c.time).toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'}));
    dashChart.data.datasets[0].data = data.candles.map(c => c.close);
    dashChart.update('none');
    // Show last price
    const last = data.candles[data.candles.length - 1];
    if (last) setEl('chartPrice', formatPrice(last.close));
  } catch(e) {}
}

function pushPriceToChart(price) {
  if (!dashChart) return;
  const now = new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  dashChart.data.labels.push(now);
  dashChart.data.datasets[0].data.push(price);
  if (dashChart.data.labels.length > MAX_POINTS) {
    dashChart.data.labels.shift();
    dashChart.data.datasets[0].data.shift();
  }
  dashChart.update('none');
  setEl('chartPrice', formatPrice(price));
}

// ── CHART — Detail candlestick (via Chart.js bar) ─────────────
let detailChart = null;

function initDetailChart(canvasId, seedData, ticker) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;

  const labels = seedData.map(c => new Date(c.time).toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'}));
  const closes = seedData.map(c => c.close);

  // Build up/down colours per bar
  const barColours = closes.map((c, i) => i === 0 ? '#f59e0b' : c >= closes[i-1] ? '#22c55e' : '#ef4444');

  detailChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Close',
          data: closes,
          backgroundColor: barColours,
          borderColor: barColours,
          borderWidth: 0,
          borderRadius: 1,
          barPercentage: 0.8,
        },
        {
          label: 'Price Line',
          data: closes,
          type: 'line',
          borderColor: 'rgba(245,158,11,0.5)',
          backgroundColor: 'transparent',
          borderWidth: 1,
          pointRadius: 0,
          tension: 0.2,
          order: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 0 },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0e1525',
          borderColor: '#1a2640',
          borderWidth: 1,
          titleColor: '#94a3b8',
          bodyColor: '#94a3b8',
          callbacks: {
            label: ctx => ` $${ctx.raw.toFixed(4)}`,
          },
        },
      },
      scales: {
        x: {
          ticks: { color: '#475569', font: { size: 9, family: 'DM Mono' }, maxTicksLimit: 10 },
          grid: { display: false },
        },
        y: {
          position: 'right',
          ticks: { color: '#475569', font: { size: 9, family: 'DM Mono' }, callback: v => '$' + v.toFixed(2) },
          grid: { color: 'rgba(255,255,255,0.04)' },
        },
      },
    },
  });

  // Live push to detail chart
  if (typeof DETAIL_TICKER !== 'undefined') {
    const origCallback = wsCallback;
    wsCallback = function(tick) {
      if (origCallback) origCallback(tick);
      pushToDetailChart(tick.price);
    };
  }
}

function pushToDetailChart(price) {
  if (!detailChart) return;
  const prev   = detailChart.data.datasets[0].data;
  const colour = prev.length && price >= prev[prev.length-1] ? '#22c55e' : '#ef4444';
  const now    = new Date().toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit',second:'2-digit'});
  detailChart.data.labels.push(now);
  detailChart.data.datasets[0].data.push(price);
  detailChart.data.datasets[0].backgroundColor.push(colour);
  detailChart.data.datasets[1].data.push(price);
  if (detailChart.data.labels.length > 150) {
    detailChart.data.labels.shift();
    detailChart.data.datasets[0].data.shift();
    detailChart.data.datasets[0].backgroundColor.shift();
    detailChart.data.datasets[1].data.shift();
  }
  detailChart.update('none');
}

async function loadCandles(ticker, interval) {
  document.querySelectorAll('.interval-btn').forEach(b => b.classList.remove('active-interval'));
  document.querySelector(`.interval-btn[data-interval="${interval}"]`)?.classList.add('active-interval');
  try {
    const res  = await fetch(`/analytics/${ticker}/candles/?interval=${interval}&limit=200`);
    const data = await res.json();
    if (!detailChart || !data.candles) return;
    const labels  = data.candles.map(c => new Date(c.time).toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'}));
    const closes  = data.candles.map(c => c.close);
    const colours = closes.map((c,i) => i===0?'#f59e0b': c >= closes[i-1] ? '#22c55e' : '#ef4444');
    detailChart.data.labels                          = labels;
    detailChart.data.datasets[0].data               = closes;
    detailChart.data.datasets[0].backgroundColor    = colours;
    detailChart.data.datasets[1].data               = closes;
    detailChart.update('none');
  } catch(e) {}
}

// ── UTILS ──
function setEl(id, val) { const e = document.getElementById(id); if (e) e.textContent = val; }
