from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name='Symbol',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ('ticker', models.CharField(max_length=20, unique=True)),
                ('name', models.CharField(max_length=200)),
                ('asset_type', models.CharField(choices=[('stock','Stock'),('crypto','Crypto'),('etf','ETF'),('forex','Forex')], default='stock', max_length=10)),
                ('exchange', models.CharField(blank=True, max_length=50)),
                ('sector', models.CharField(blank=True, max_length=100)),
                ('currency', models.CharField(default='USD', max_length=3)),
                ('is_active', models.BooleanField(default=True)),
                ('logo_color', models.CharField(default='#f59e0b', max_length=7)),
                ('sim_base_price', models.FloatField(default=100.0)),
                ('sim_volatility', models.FloatField(default=0.02)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['ticker']},
        ),
        migrations.CreateModel(
            name='PriceSnapshot',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ('price', models.FloatField()),
                ('open_price', models.FloatField(default=0)),
                ('high_24h', models.FloatField(default=0)),
                ('low_24h', models.FloatField(default=0)),
                ('prev_close', models.FloatField(default=0)),
                ('change', models.FloatField(default=0)),
                ('change_pct', models.FloatField(default=0)),
                ('volume', models.BigIntegerField(default=0)),
                ('market_cap', models.FloatField(default=0)),
                ('recorded_at', models.DateTimeField(auto_now=True)),
                ('symbol', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='snapshot', to='market.symbol')),
            ],
        ),
        migrations.CreateModel(
            name='OHLCV',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ('interval', models.CharField(choices=[('1m','1 Minute'),('5m','5 Minutes'),('15m','15 Minutes'),('1h','1 Hour'),('1d','1 Day')], default='1m', max_length=3)),
                ('open_price', models.FloatField()),
                ('high_price', models.FloatField()),
                ('low_price', models.FloatField()),
                ('close_price', models.FloatField()),
                ('volume', models.BigIntegerField(default=0)),
                ('timestamp', models.DateTimeField()),
                ('symbol', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ohlcv', to='market.symbol')),
            ],
            options={'ordering': ['timestamp']},
        ),
        migrations.AddIndex(model_name='ohlcv', index=models.Index(fields=['symbol', 'interval', 'timestamp'], name='market_ohlcv_sym_int_ts_idx')),
        migrations.AlterUniqueTogether(name='ohlcv', unique_together={('symbol', 'interval', 'timestamp')}),
    ]
