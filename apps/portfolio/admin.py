from django.contrib import admin
from .models import Portfolio, Holding, Trade, Watchlist

admin.site.register(Watchlist)

@admin.register(Holding)
class HoldingAdmin(admin.ModelAdmin):
    list_display = ['user', 'symbol', 'quantity', 'avg_cost']

@admin.register(Trade)
class TradeAdmin(admin.ModelAdmin):
    list_display = ['user', 'symbol', 'side', 'quantity', 'price', 'executed_at']
    list_filter  = ['side']
