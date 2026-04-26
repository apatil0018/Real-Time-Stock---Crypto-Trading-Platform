# 📈 TradeFlow — Real-Time Stock & Crypto Trading Platform

An industry-level trading dashboard built with Django Channels (WebSockets), Chart.js,
Geometric Brownian Motion price simulation, and a Bloomberg Terminal-inspired dark UI.

---

## 🚀 Quick Start

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py loaddata apps/market/fixtures/symbols.json
python manage.py createsuperuser

# Run with WebSocket support (required)
daphne -p 8000 config.asgi:application
```

Visit → **http://localhost:8000**

---

## ✨ Features

### Real-Time Market Feed
- WebSocket price streaming via Django Channels
- Geometric Brownian Motion (GBM) price engine with realistic drift + volatility
- Live ticker tape in the nav bar
- Price flash animations (green/red on tick)
- Auto-reconnect on disconnect

### Charts
- **Dashboard**: Continuous live line chart powered by Chart.js, streaming prices every 2s
- **Symbol Detail**: Bar/line hybrid candlestick chart with interval switcher (1m/5m/15m/1h/1d)
- Colour-coded bars (green = up, red = down)
- Dynamic candle loading from DB or synthetic GBM seed data

### Portfolio (Paper Trading)
- Execute Buy / Sell orders at live simulated prices
- Automatic holding tracking with weighted average cost
- Unrealized P&L and % return per position
- Full trade history log

### Watchlist
- Per-user symbol watchlist
- Live price + change % updated on every tick
- Add/remove from any market page

### Price Alerts
- Conditions: Price above / below, % gain, % drop
- Real-time evaluation in WebSocket consumer
- Browser notification when triggered
- Toast notification in UI

---

## 📁 Project Structure

```
tradeflow/
├── config/               # Django + ASGI + URLs
├── apps/
│   ├── core/             # User model, auth, dashboard, template tags
│   ├── market/           # Symbol, PriceSnapshot, OHLCV, WS consumer, GBM simulator
│   ├── portfolio/        # Watchlist, Portfolio, Holding, Trade
│   ├── alerts/           # PriceAlert — condition evaluation in WS
│   └── analytics/        # Candle data API, market stats
├── static/
│   ├── css/trade.css     # Bloomberg-dark design system
│   └── js/trade.js       # WS client, Chart.js wiring, trade + alert logic
└── templates/
    ├── core/             # base.html, login, register, dashboard
    ├── market/           # overview.html, detail.html
    └── portfolio/        # portfolio.html
```

---

## 🎨 Design System

| Element           | Value                                       |
|---|---|
| Font (UI)         | Cabinet Grotesk — 400/700/900               |
| Font (Data)       | DM Mono — 300/400/500                       |
| Background        | `#05070d` obsidian navy                     |
| Accent            | `#f59e0b` amber (Bloomberg gold)            |
| Bull colour       | `#22c55e` emerald green                     |
| Bear colour       | `#ef4444` red                               |
| Overlay           | CSS scanline repeating-linear-gradient      |

---

## 🔌 Live Market Data (Production)

Replace the GBM simulation with real data by setting `MARKET_DATA_PROVIDER` in `settings.py`:

### Alpha Vantage
```python
MARKET_DATA_PROVIDER = 'alphaVantage'
ALPHA_VANTAGE_KEY    = 'YOUR_KEY'
```
```bash
pip install alpha_vantage
```

### Polygon.io
```python
MARKET_DATA_PROVIDER = 'polygon'
POLYGON_API_KEY      = 'YOUR_KEY'
```
```bash
pip install polygon-api-client
```

### Binance (Crypto)
```python
MARKET_DATA_PROVIDER = 'binance'
BINANCE_API_KEY      = 'YOUR_KEY'
```
```bash
pip install python-binance
```

In `apps/market/consumers.py`, replace the `tick_loop` body with a call to your
provider's WebSocket stream and map the response to the same `tick_msg` dict shape.

---

## 📊 Pre-loaded Symbols (20 total)

| Type   | Symbols                                              |
|---|---|
| Stocks | AAPL, MSFT, GOOGL, AMZN, NVDA, META, TSLA, NFLX, JPM, GS |
| Crypto | BTC-USD, ETH-USD, SOL-USD, BNB-USD, XRP-USD, DOGE-USD     |
| ETF    | SPY, QQQ, VTI, GLD                                        |

---

## ⚙️ WebSocket Protocol

```
Client → Server:
  {"action":"subscribe","tickers":["AAPL","BTC-USD"]}
  {"action":"unsubscribe","tickers":["AAPL"]}
  {"action":"ping"}

Server → Client (every 2s per subscribed ticker):
  {"type":"tick","ticker":"AAPL","price":189.52,"change_pct":0.34,
   "high_24h":190.1,"low_24h":187.3,"volume":48293821,"ts":"..."}

  {"type":"alert_triggered","ticker":"AAPL","price":192.0,
   "message":"AAPL Price above 190.0000"}
```

---

## 🚢 Production Deployment

```bash
pip install channels-redis daphne
```

```python
# settings.py
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {'hosts': [('127.0.0.1', 6379)]},
    }
}
```

```bash
python manage.py collectstatic
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```
