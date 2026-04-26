from django.db import models
from django.conf import settings
import uuid


class Watchlist(models.Model):
    user    = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    symbols = models.ManyToManyField('market.Symbol', blank=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user}'s Watchlist"


class Portfolio(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portfolios')
    name        = models.CharField(max_length=100, default='My Portfolio')
    description = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} — {self.name}"

    def total_value(self):
        return sum(h.current_value() for h in self.holdings.all())

    def total_pnl(self):
        return sum(h.unrealized_pnl() for h in self.holdings.all())


class Holding(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='holdings')
    portfolio   = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='holdings', null=True, blank=True)
    symbol      = models.ForeignKey('market.Symbol', on_delete=models.CASCADE)
    quantity    = models.FloatField()
    avg_cost    = models.FloatField(help_text='Average cost per unit')
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'symbol')

    def __str__(self):
        return f"{self.user} — {self.quantity} {self.symbol.ticker}"

    def current_price(self):
        snap = getattr(self.symbol, 'snapshot', None)
        return snap.price if snap else self.avg_cost

    def current_value(self):
        return self.quantity * self.current_price()

    def cost_basis(self):
        return self.quantity * self.avg_cost

    def unrealized_pnl(self):
        return self.current_value() - self.cost_basis()

    def unrealized_pnl_pct(self):
        cb = self.cost_basis()
        return (self.unrealized_pnl() / cb * 100) if cb else 0


class Trade(models.Model):
    SIDES = [('buy','Buy'),('sell','Sell')]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trades')
    symbol     = models.ForeignKey('market.Symbol', on_delete=models.CASCADE)
    side       = models.CharField(max_length=4, choices=SIDES)
    quantity   = models.FloatField()
    price      = models.FloatField()
    fee        = models.FloatField(default=0)
    executed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-executed_at']

    def total_value(self):
        return self.quantity * self.price

    def __str__(self):
        return f"{self.side.upper()} {self.quantity} {self.symbol.ticker} @ {self.price}"
