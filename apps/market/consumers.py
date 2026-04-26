import json, asyncio, random
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone


GLOBAL_FEED_GROUP = 'market_global'


class MarketConsumer(AsyncWebsocketConsumer):
    """
    WebSocket endpoint for live price streaming.
    Clients send: {"action":"subscribe","tickers":["AAPL","BTC-USD"]}
    Server sends: {"type":"tick","ticker":"AAPL","price":182.34,...}
    """

    async def connect(self):
        self.user            = self.scope['user']
        self.subscribed      = set()
        self.personal_group  = f'user_{self.user.id}' if self.user.is_authenticated else None

        await self.channel_layer.group_add(GLOBAL_FEED_GROUP, self.channel_name)
        if self.personal_group:
            await self.channel_layer.group_add(self.personal_group, self.channel_name)

        await self.accept()
        self.running = True
        asyncio.ensure_future(self.tick_loop())

    async def disconnect(self, code):
        self.running = False
        await self.channel_layer.group_discard(GLOBAL_FEED_GROUP, self.channel_name)
        if self.personal_group:
            await self.channel_layer.group_discard(self.personal_group, self.channel_name)

    async def receive(self, text_data):
        try:
            data   = json.loads(text_data)
            action = data.get('action')

            if action == 'subscribe':
                tickers = data.get('tickers', [])
                self.subscribed.update(t.upper() for t in tickers[:30])
                await self.send(text_data=json.dumps({
                    'type': 'subscribed',
                    'tickers': list(self.subscribed),
                }))

            elif action == 'unsubscribe':
                tickers = data.get('tickers', [])
                self.subscribed -= {t.upper() for t in tickers}

            elif action == 'ping':
                await self.send(text_data=json.dumps({'type': 'pong'}))

        except Exception:
            pass

    async def tick_loop(self):
        """Generate price ticks every 2 seconds for subscribed symbols."""
        from apps.market.simulator import get_engine
        symbols_cache = {}

        while self.running:
            if self.subscribed:
                symbols = await self.load_symbols(list(self.subscribed))
                ticks   = []

                for sym in symbols:
                    engine = get_engine(sym['ticker'], sym['sim_base_price'], sym['sim_volatility'])
                    data   = engine.tick()

                    tick_msg = {
                        'type':        'tick',
                        'ticker':      sym['ticker'],
                        'name':        sym['name'],
                        'asset_type':  sym['asset_type'],
                        'price':       data['price'],
                        'open':        data['open'],
                        'high_24h':    data['high_24h'],
                        'low_24h':     data['low_24h'],
                        'prev_close':  data['prev_close'],
                        'change':      data['change'],
                        'change_pct':  data['change_pct'],
                        'volume':      data['volume'],
                        'ts':          data['ts'],
                    }
                    ticks.append(tick_msg)

                    # Persist snapshot async
                    asyncio.ensure_future(self.save_snapshot(sym['ticker'], data))

                    # Check alerts
                    if self.user.is_authenticated:
                        asyncio.ensure_future(
                            self.check_alerts(sym['ticker'], data['price'], data['change_pct'])
                        )

                for tick in ticks:
                    try:
                        await self.send(text_data=json.dumps(tick))
                    except Exception:
                        return

            await asyncio.sleep(2)

    async def price_alert(self, event):
        """Push alert triggered by another consumer/task."""
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def load_symbols(self, tickers):
        from apps.market.models import Symbol
        return list(Symbol.objects.filter(ticker__in=tickers, is_active=True)
                    .values('ticker', 'name', 'asset_type', 'sim_base_price', 'sim_volatility'))

    @database_sync_to_async
    def save_snapshot(self, ticker, data):
        from apps.market.models import Symbol, PriceSnapshot
        try:
            sym = Symbol.objects.get(ticker=ticker)
            PriceSnapshot.objects.update_or_create(
                symbol=sym,
                defaults={
                    'price':      data['price'],
                    'open_price': data['open'],
                    'high_24h':   data['high_24h'],
                    'low_24h':    data['low_24h'],
                    'prev_close': data['prev_close'],
                    'change':     data['change'],
                    'change_pct': data['change_pct'],
                    'volume':     data['volume'],
                }
            )
        except Exception:
            pass

    @database_sync_to_async
    def check_alerts(self, ticker, price, change_pct):
        from apps.alerts.models import PriceAlert
        from django.utils import timezone
        alerts = PriceAlert.objects.filter(
            user=self.user, symbol__ticker=ticker, is_active=True
        ).select_related('symbol')

        triggered = []
        for alert in alerts:
            fired = False
            if alert.condition == 'above' and price >= alert.target_price:
                fired = True
            elif alert.condition == 'below' and price <= alert.target_price:
                fired = True
            elif alert.condition == 'pct_up' and change_pct >= alert.target_pct:
                fired = True
            elif alert.condition == 'pct_down' and change_pct <= -abs(alert.target_pct):
                fired = True

            if fired:
                alert.is_active      = False
                alert.triggered_at   = timezone.now()
                alert.triggered_price = price
                alert.save(update_fields=['is_active', 'triggered_at', 'triggered_price'])
                triggered.append({
                    'type':    'alert_triggered',
                    'ticker':  ticker,
                    'price':   price,
                    'message': f"{alert.symbol.ticker} {alert.get_condition_display()} {alert.target_price:.4f}",
                })

        # Push triggered alerts to WebSocket
        if triggered and self.personal_group:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            layer = get_channel_layer()
            for msg in triggered:
                async_to_sync(layer.group_send)(self.personal_group, {
                    'type': 'price_alert', **msg
                })
