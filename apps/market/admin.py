from django.contrib import admin
from .models import Symbol, PriceSnapshot, OHLCV

@admin.register(Symbol)
class SymbolAdmin(admin.ModelAdmin):
    list_display = ['ticker', 'name', 'asset_type', 'exchange', 'sim_base_price', 'is_active']
    list_filter  = ['asset_type', 'is_active']
    list_editable = ['is_active', 'sim_base_price']

@admin.register(PriceSnapshot)
class PriceSnapshotAdmin(admin.ModelAdmin):
    list_display = ['symbol', 'price', 'change_pct', 'volume', 'recorded_at']
    readonly_fields = ['recorded_at']

admin.site.register(OHLCV)
