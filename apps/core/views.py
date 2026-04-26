from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import User
import random

COLORS = ['#f59e0b','#10b981','#3b82f6','#8b5cf6','#ef4444','#06b6d4','#f97316','#ec4899']

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        user = authenticate(request, username=request.POST.get('username'), password=request.POST.get('password'))
        if user:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid credentials')
    return render(request, 'core/login.html')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        un = request.POST.get('username', '').strip()
        pw = request.POST.get('password', '')
        dn = request.POST.get('display_name', un)
        if User.objects.filter(username=un).exists():
            messages.error(request, 'Username taken')
            return render(request, 'core/register.html')
        user = User.objects.create_user(username=un, password=pw, display_name=dn, avatar_color=random.choice(COLORS))
        login(request, user)
        return redirect('dashboard')
    return render(request, 'core/register.html')

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def dashboard(request):
    from apps.market.models import Symbol, PriceSnapshot
    from apps.portfolio.models import Holding, Watchlist
    from apps.alerts.models import PriceAlert

    watchlist = Watchlist.objects.filter(user=request.user).select_related('symbol').first()
    watched   = watchlist.symbols.all() if watchlist else Symbol.objects.none()
    holdings  = Holding.objects.filter(user=request.user).select_related('symbol')
    alerts    = PriceAlert.objects.filter(user=request.user, is_active=True)[:5]

    # Recent snapshots for watched symbols
    snaps = {}
    for sym in watched:
        s = PriceSnapshot.objects.filter(symbol=sym).order_by('-recorded_at').first()
        if s:
            snaps[sym.ticker] = s

    portfolio_value = sum(h.current_value() for h in holdings)

    context = {
        'watched': watched,
        'snaps': snaps,
        'holdings': holdings,
        'portfolio_value': portfolio_value,
        'alerts': alerts,
        'active_alerts': alerts.count(),
        'symbols_json': list(watched.values_list('ticker', flat=True)),
    }
    return render(request, 'core/dashboard.html', context)
