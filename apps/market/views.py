from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Symbol, PriceSnapshot, OHLCV
from apps.portfolio.models import Watchlist
import json


@login_required
def market_overview(request):
    symbols = Symbol.objects.filter(is_active=True).prefetch_related('snapshot')
    return render(request, 'market/overview.html', {'symbols': symbols})


@login_required
def symbol_detail(request, ticker):
    symbol   = get_object_or_404(Symbol, ticker=ticker.upper())
    snapshot = PriceSnapshot.objects.filter(symbol=symbol).first()
    candles  = list(OHLCV.objects.filter(symbol=symbol, interval='1m')
                    .order_by('timestamp').values('timestamp','open_price','high_price','low_price','close_price','volume')[:500])

    watchlist, _ = Watchlist.objects.get_or_create(user=request.user)
    is_watched   = watchlist.symbols.filter(ticker=ticker).exists()

    return render(request, 'market/detail.html', {
        'symbol':     symbol,
        'snapshot':   snapshot,
        'candles_json': json.dumps([{
            'time':  c['timestamp'].isoformat(),
            'open':  c['open_price'],
            'high':  c['high_price'],
            'low':   c['low_price'],
            'close': c['close_price'],
            'volume':c['volume'],
        } for c in candles]),
        'is_watched': is_watched,
    })


@login_required
def symbols_json(request):
    tickers = request.GET.get('tickers', '')
    qs = Symbol.objects.filter(is_active=True)
    if tickers:
        qs = qs.filter(ticker__in=tickers.upper().split(','))
    data = []
    for s in qs:
        snap = getattr(s, 'snapshot', None)
        data.append({
            'ticker':      s.ticker,
            'name':        s.name,
            'asset_type':  s.asset_type,
            'logo_color':  s.logo_color,
            'price':       snap.price if snap else s.sim_base_price,
            'change_pct':  snap.change_pct if snap else 0,
            'change':      snap.change if snap else 0,
            'volume':      snap.volume if snap else 0,
        })
    return JsonResponse({'symbols': data})


@login_required
@require_POST
def toggle_watchlist(request, ticker):
    symbol    = get_object_or_404(Symbol, ticker=ticker.upper())
    watchlist, _ = Watchlist.objects.get_or_create(user=request.user)
    if watchlist.symbols.filter(ticker=ticker).exists():
        watchlist.symbols.remove(symbol)
        watched = False
    else:
        watchlist.symbols.add(symbol)
        watched = True
    return JsonResponse({'watched': watched})
