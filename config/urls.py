from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls')),
    path('market/', include('apps.market.urls')),
    path('portfolio/', include('apps.portfolio.urls')),
    path('alerts/', include('apps.alerts.urls')),
    path('analytics/', include('apps.analytics.urls')),
]
