from django.urls import path
from . import views
urlpatterns = [
    path('', views.portfolio_view, name='portfolio'),
    path('trade/', views.execute_trade, name='execute_trade'),
]
