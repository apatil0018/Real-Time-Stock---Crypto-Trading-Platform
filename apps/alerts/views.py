from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_http_methods
from apps.market.models import Symbol
from .models import PriceAlert
import json


@login_required
def list_alerts(request):
    alerts = PriceAlert.objects.filter(user=request.user).select_related('symbol').order_by('-created_at')
    return JsonResponse({'alerts': [{
        'id': str(a.id), 'ticker': a.symbol.ticker,
        'condition': a.condition, 'condition_label': a.get_condition_display(),
        'target_price': a.target_price, 'target_pct': a.target_pct,
        'note': a.note, 'is_active': a.is_active,
        'triggered_at': a.triggered_at.isoformat() if a.triggered_at else None,
        'triggered_price': a.triggered_price,
        'created_at': a.created_at.isoformat(),
    } for a in alerts]})


@login_required
@require_POST
def create_alert(request):
    data   = json.loads(request.body)
    ticker = data.get('ticker', '').upper()
    symbol = get_object_or_404(Symbol, ticker=ticker)
    alert  = PriceAlert.objects.create(
        user=request.user, symbol=symbol,
        condition=data.get('condition', 'above'),
        target_price=float(data.get('target_price', 0)),
        target_pct=float(data.get('target_pct', 0)),
        note=data.get('note', ''),
    )
    return JsonResponse({'id': str(alert.id), 'success': True})


@login_required
@require_http_methods(['DELETE'])
def delete_alert(request, alert_id):
    a = get_object_or_404(PriceAlert, id=alert_id, user=request.user)
    a.delete()
    return JsonResponse({'success': True})
