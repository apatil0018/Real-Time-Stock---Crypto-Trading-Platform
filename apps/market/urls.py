from django.urls import path
from . import views
urlpatterns = [
    path('', views.market_overview, name='market_overview'),
    path('symbols.json', views.symbols_json, name='symbols_json'),
    path('<str:ticker>/', views.symbol_detail, name='symbol_detail'),
    path('<str:ticker>/watchlist/', views.toggle_watchlist, name='toggle_watchlist'),
]
