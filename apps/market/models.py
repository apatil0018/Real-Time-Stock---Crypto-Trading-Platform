from django.db import models
import uuid


class Symbol(models.Model):
    ASSET_TYPES = [('stock','Stock'),('crypto','Crypto'),('etf','ETF'),('forex','Forex')]

    ticker      = models.CharField(max_length=20, unique=True)
    name        = models.CharField(max_length=200)
    asset_type  = models.CharField(max_length=10, choices=ASSET_TYPES, default='stock')
    exchange    = models.CharField(max_length=50, blank=True)
    sector      = models.CharField(max_length=100, blank=True)
    currency    = models.CharField(max_length=3, default='USD')
    is_active   = models.BooleanField(default=True)
    logo_color  = models.CharField(max_length=7, default='#f59e0b')

    # Simulation base price — real providers override this
    sim_base_price = models.FloatField(default=100.0)
    sim_volatility = models.FloatField(default=0.02, help_text='Std dev as fraction of price per tick')

    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ticker']

    def __str__(self):
        return f"{self.ticker} — {self.name}"

    def type_badge_color(self):
        return {'stock':'#f59e0b','crypto':'#8b5cf6','etf':'#10b981','forex':'#3b82f6'}.get(self.asset_type,'#6b7280')


class PriceSnapshot(models.Model):
    """Latest tick for a symbol — one row updated in place per symbol."""
    symbol       = models.OneToOneField(Symbol, on_delete=models.CASCADE, related_name='snapshot')
    price        = models.FloatField()
    open_price   = models.FloatField(default=0)
    high_24h     = models.FloatField(default=0)
    low_24h      = models.FloatField(default=0)
    prev_close   = models.FloatField(default=0)
    change       = models.FloatField(default=0)       # absolute
    change_pct   = models.FloatField(default=0)       # percent
    volume       = models.BigIntegerField(default=0)
    market_cap   = models.FloatField(default=0)
    recorded_at  = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.symbol.ticker} @ {self.price:.4f}"

    def is_up(self):
        return self.change_pct >= 0

    def formatted_price(self):
        if self.price >= 1000:
            return f"{self.price:,.2f}"
        elif self.price >= 1:
            return f"{self.price:.4f}"
        return f"{self.price:.6f}"


class OHLCV(models.Model):
    """1-minute candles for charting."""
    INTERVALS = [('1m','1 Minute'),('5m','5 Minutes'),('15m','15 Minutes'),('1h','1 Hour'),('1d','1 Day')]

    symbol      = models.ForeignKey(Symbol, on_delete=models.CASCADE, related_name='ohlcv')
    interval    = models.CharField(max_length=3, choices=INTERVALS, default='1m')
    open_price  = models.FloatField()
    high_price  = models.FloatField()
    low_price   = models.FloatField()
    close_price = models.FloatField()
    volume      = models.BigIntegerField(default=0)
    timestamp   = models.DateTimeField()

    class Meta:
        ordering = ['timestamp']
        unique_together = ('symbol', 'interval', 'timestamp')
        indexes = [models.Index(fields=['symbol', 'interval', 'timestamp'])]

    def __str__(self):
        return f"{self.symbol.ticker} {self.interval} @ {self.timestamp}"
