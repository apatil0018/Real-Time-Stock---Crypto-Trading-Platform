from django.urls import path
from . import views
urlpatterns = [
    path('<str:ticker>/candles/', views.candle_data, name='candle_data'),
    path('stats/', views.market_stats, name='market_stats'),
]
