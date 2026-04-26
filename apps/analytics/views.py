from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from apps.market.models import Symbol, OHLCV
from apps.market.simulator import get_engine
import json


@login_required
def candle_data(request, ticker):
    interval = request.GET.get('interval', '1m')
    limit    = int(request.GET.get('limit', 200))
    symbol   = get_object_or_404(Symbol, ticker=ticker.upper())
    candles  = OHLCV.objects.filter(symbol=symbol, interval=interval).order_by('timestamp')[:limit]

    # If no real candles, generate synthetic ones via simulator
    if not candles:
        engine = get_engine(symbol.ticker, symbol.sim_base_price, symbol.sim_volatility)
        from datetime import datetime, timezone, timedelta
        data = []
        base_ts = datetime.now(timezone.utc) - timedelta(minutes=limit)
        for i in range(limit):
            tick = engine.tick()
            ts   = (base_ts + timedelta(minutes=i)).isoformat()
            data.append({'time': ts, 'open': tick['open'], 'high': tick['high_24h'],
                         'low': tick['low_24h'], 'close': tick['price'], 'volume': tick['volume']})
        return JsonResponse({'candles': data, 'ticker': ticker})

    return JsonResponse({'candles': [{
        'time':   c.timestamp.isoformat(),
        'open':   c.open_price, 'high':   c.high_price,
        'low':    c.low_price,  'close':  c.close_price,
        'volume': c.volume,
    } for c in candles], 'ticker': ticker})


@login_required
def market_stats(request):
    from apps.market.models import PriceSnapshot
    snaps = PriceSnapshot.objects.select_related('symbol').all()
    gainers = sorted(snaps, key=lambda s: s.change_pct, reverse=True)[:5]
    losers  = sorted(snaps, key=lambda s: s.change_pct)[:5]
    return JsonResponse({
        'gainers': [{'ticker': s.symbol.ticker, 'name': s.symbol.name,
                     'price': s.price, 'change_pct': s.change_pct} for s in gainers],
        'losers':  [{'ticker': s.symbol.ticker, 'name': s.symbol.name,
                     'price': s.price, 'change_pct': s.change_pct} for s in losers],
    })
