"""
Market price simulation using Geometric Brownian Motion (GBM).
In production replace with live feed from Alpha Vantage / Polygon / Binance.
"""
import math, random
from datetime import datetime, timezone


class PriceEngine:
    """
    Simulates realistic price ticks using GBM:
       dS = S * (μ dt + σ dW)
    where dW ~ N(0, sqrt(dt)).
    """

    def __init__(self, base_price: float, volatility: float = 0.02,
                 drift: float = 0.0001, tick_dt: float = 1/3600):
        self.price      = base_price
        self.open       = base_price
        self.prev_close = base_price * (1 + random.gauss(0, 0.01))
        self.high       = base_price
        self.low        = base_price
        self.volatility = volatility
        self.drift      = drift
        self.tick_dt    = tick_dt
        self.volume     = random.randint(100_000, 10_000_000)

    def tick(self) -> dict:
        """Advance one time step and return price data."""
        # GBM step
        z        = random.gauss(0, 1)
        log_ret  = (self.drift - 0.5 * self.volatility**2) * self.tick_dt \
                   + self.volatility * math.sqrt(self.tick_dt) * z
        self.price *= math.exp(log_ret)

        # Add occasional jump (news event simulation)
        if random.random() < 0.002:
            jump = random.gauss(0, 0.015)
            self.price *= math.exp(jump)

        # Update 24h high/low
        self.high = max(self.high, self.price)
        self.low  = min(self.low, self.price)

        # Volume random walk
        self.volume += random.randint(500, 50_000)

        change     = self.price - self.prev_close
        change_pct = (change / self.prev_close) * 100 if self.prev_close else 0

        return {
            'price':       round(self.price, 6),
            'open':        round(self.open, 6),
            'high_24h':    round(self.high, 6),
            'low_24h':     round(self.low, 6),
            'prev_close':  round(self.prev_close, 6),
            'change':      round(change, 6),
            'change_pct':  round(change_pct, 4),
            'volume':      self.volume,
            'ts':          datetime.now(timezone.utc).isoformat(),
        }


# Singleton registry — one engine per ticker
_engines: dict[str, PriceEngine] = {}


def get_engine(ticker: str, base_price: float, volatility: float) -> PriceEngine:
    if ticker not in _engines:
        _engines[ticker] = PriceEngine(base_price, volatility)
    return _engines[ticker]


def tick_all(symbols) -> dict:
    """Tick all symbols and return {ticker: price_data}."""
    result = {}
    for sym in symbols:
        engine = get_engine(sym.ticker, sym.sim_base_price, sym.sim_volatility)
        data   = engine.tick()
        result[sym.ticker] = data
    return result
