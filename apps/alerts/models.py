from django.db import models
from django.conf import settings
import uuid

CONDITIONS = [
    ('above',   'Price above'),
    ('below',   'Price below'),
    ('pct_up',  '% gain above'),
    ('pct_down','% drop below'),
]

class PriceAlert(models.Model):
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user            = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='price_alerts')
    symbol          = models.ForeignKey('market.Symbol', on_delete=models.CASCADE)
    condition       = models.CharField(max_length=10, choices=CONDITIONS)
    target_price    = models.FloatField(default=0)
    target_pct      = models.FloatField(default=0)
    note            = models.CharField(max_length=200, blank=True)
    is_active       = models.BooleanField(default=True)
    triggered_at    = models.DateTimeField(null=True, blank=True)
    triggered_price = models.FloatField(null=True, blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.symbol.ticker} {self.get_condition_display()} {self.target_price}"
