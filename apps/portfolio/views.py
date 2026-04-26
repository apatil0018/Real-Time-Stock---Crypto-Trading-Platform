from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Portfolio, Holding, Trade, Watchlist
from apps.market.models import Symbol
import json


@login_required
def portfolio_view(request):
    holdings = Holding.objects.filter(user=request.user).select_related('symbol', 'symbol__snapshot')
    trades   = Trade.objects.filter(user=request.user).select_related('symbol')[:50]
    total_value  = sum(h.current_value() for h in holdings)
    total_cost   = sum(h.cost_basis() for h in holdings)
    total_pnl    = total_value - total_cost
    total_pnl_pct = (total_pnl / total_cost * 100) if total_cost else 0
    return render(request, 'portfolio/portfolio.html', {
        'holdings': holdings, 'trades': trades,
        'total_value': total_value, 'total_pnl': total_pnl,
        'total_pnl_pct': total_pnl_pct,
    })


@login_required
@require_POST
def execute_trade(request):
    data     = json.loads(request.body)
    ticker   = data.get('ticker', '').upper()
    side     = data.get('side', 'buy')
    qty      = float(data.get('quantity', 0))
    symbol   = get_object_or_404(Symbol, ticker=ticker)
    snap     = getattr(symbol, 'snapshot', None)
    price    = snap.price if snap else symbol.sim_base_price

    if qty <= 0:
        return JsonResponse({'error': 'Quantity must be positive'}, status=400)

    trade = Trade.objects.create(user=request.user, symbol=symbol, side=side, quantity=qty, price=price)

    # Update holding
    holding, created = Holding.objects.get_or_create(
        user=request.user, symbol=symbol,
        defaults={'quantity': 0, 'avg_cost': price}
    )
    if side == 'buy':
        total_cost  = holding.quantity * holding.avg_cost + qty * price
        holding.quantity += qty
        holding.avg_cost  = total_cost / holding.quantity if holding.quantity else price
    else:
        holding.quantity  = max(0, holding.quantity - qty)

    if holding.quantity <= 0:
        holding.delete()
    else:
        holding.save()

    return JsonResponse({
        'success': True,
        'trade_id': str(trade.id),
        'price': price,
        'total': qty * price,
    })
