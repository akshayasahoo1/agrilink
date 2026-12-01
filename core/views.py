from collections import defaultdict
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max, OuterRef, Subquery
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AlertForm, ListingForm, OfferForm, PriceForm, ProfileForm, RegisterForm
from .models import Alert, Commodity, Listing, Market, Notification, Offer, PriceEntry, Profile, notify


# ---------- helpers ----------
def role_required(role):
    def deco(f):
        @wraps(f)
        def w(request, *a, **k):
            if request.user.profile.role != role:
                messages.error(request, f'That page is only for {"farmers" if role == "farmer" else "buyers"}.')
                return redirect('dashboard')
            return f(request, *a, **k)
        return login_required(w)
    return deco


def stats(c):
    """Latest average price, 7-day change and best market for a commodity."""
    ents = PriceEntry.objects.filter(commodity=c)
    last = ents.aggregate(d=Max('date'))['d']
    if not last:
        return None
    cur = ents.filter(date=last).aggregate(a=Avg('modal_price'))['a']
    pd = ents.filter(date__lte=last - timedelta(days=7)).aggregate(d=Max('date'))['d']
    prev = ents.filter(date=pd).aggregate(a=Avg('modal_price'))['a'] if pd else cur
    best = ents.filter(date=last).select_related('market').order_by('-modal_price').first()
    cur = round(cur)
    return {'c': c, 'cur': cur, 'change': round((cur - prev) / prev * 100, 1) if prev else 0,
            'best': best, 'date': last, 'above_msp': round((cur - c.msp) / c.msp * 100, 1) if c.msp else None}


def movers(n=6):
    rows = [s for s in map(stats, Commodity.objects.all()) if s]
    return sorted(rows, key=lambda s: -abs(s['change']))[:n]


def series(c, days=30):
    since = timezone.localdate() - timedelta(days=days)
    by_date, by_mk = defaultdict(list), defaultdict(dict)
    for r in PriceEntry.objects.filter(commodity=c, date__gte=since).select_related('market').order_by('date'):
        by_date[r.date].append(r.modal_price)
        by_mk[r.market.name][r.date] = r.modal_price
    dates = sorted(by_date)
    avg = [round(sum(by_date[d]) / len(by_date[d])) for d in dates]
    return {'labels': [d.strftime('%d %b') for d in dates], 'avg': avg,
            'markets': {n: [v.get(d) for d in dates] for n, v in list(by_mk.items())[:4]},
            'forecast': forecast(avg)}


def forecast(avg, n=7):
    pts = avg[-14:]
    if len(pts) < 4:
        return []
    xs = list(range(len(pts)))
    mx, my = sum(xs) / len(xs), sum(pts) / len(pts)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, pts)) / sum((x - mx) ** 2 for x in xs)
    return [round(my + slope * (len(pts) - 1 + i - mx)) for i in range(1, n + 1)]


def latest_rates():
    sub = PriceEntry.objects.filter(commodity=OuterRef('commodity'), market=OuterRef('market')).order_by('-date').values('id')[:1]
    return PriceEntry.objects.filter(id=Subquery(sub)).select_related('commodity', 'market')


def form_page(request, form, title, sub='', label='Save', footer=''):
    return render(request, 'form.html', {'form': form, 'title': title, 'sub': sub, 'label': label, 'footer': footer})


# ---------- public pages ----------
def home(request):
    return render(request, 'home.html', {
        'movers': movers(6), 'n_markets': Market.objects.count(), 'n_crops': Commodity.objects.count(),
        'n_farmers': Profile.objects.filter(role='farmer').count(),
        'n_listings': Listing.objects.filter(status='open').count(),
        'latest': Listing.objects.filter(status='open')[:3]})


def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        messages.success(request, 'Welcome to AgriLink! Your account is ready.')
        return redirect('dashboard')
    return form_page(request, form, 'Create your account', 'Free for farmers and buyers.', 'Create account',
                     'Already registered? <a href="/login/">Log in</a>')


def prices(request):
    q, cat = request.GET.get('q', '').strip(), request.GET.get('category', '')
    cs = Commodity.objects.all()
    if q:
        cs = cs.filter(name__icontains=q)
    if cat:
        cs = cs.filter(category=cat)
    rows = [s for s in map(stats, cs) if s]
    return render(request, 'prices.html', {'rows': rows, 'q': q, 'cat': cat, 'cats': Commodity.CATEGORIES})


def commodity(request, pk):
    c = get_object_or_404(Commodity, pk=pk)
    s = stats(c)
    ser = series(c, 30)
    today = list(latest_rates().filter(commodity=c).order_by('-modal_price'))
    for e in today:
        e.diff = e.modal_price - s['cur'] if s else 0
    fc = ser['forecast']
    trend = None
    if fc and s:
        d = round((fc[-1] - s['cur']) / s['cur'] * 100, 1)
        trend = {'pct': d, 'dir': 'rising' if d > 1 else 'falling' if d < -1 else 'stable'}
    return render(request, 'commodity.html', {
        'c': c, 's': s, 'ser': ser, 'rates': today, 'trend': trend, 'fc': fc,
        'n_listings': Listing.objects.filter(commodity=c, status='open').count(),
        'bar': {'labels': [e.market.name for e in today], 'modal': [e.modal_price for e in today]}})


def api_series(request, pk):
    c = get_object_or_404(Commodity, pk=pk)
    try:
        days = min(max(int(request.GET.get('days', 30)), 7), 365)
    except ValueError:
        days = 30
    return JsonResponse(series(c, days))


def rates(request):
    qs = latest_rates()
    g = request.GET
    if g.get('commodity'):
        qs = qs.filter(commodity_id=g['commodity'])
    if g.get('state'):
        qs = qs.filter(market__state=g['state'])
    if g.get('q'):
        qs = qs.filter(market__name__icontains=g['q'])
    return render(request, 'rates.html', {
        'rows': qs.order_by('commodity__name', '-modal_price'), 'commodities': Commodity.objects.all(),
        'states': Market.objects.order_by('state').values_list('state', flat=True).distinct(), 'g': g})


def calculator(request):
    g, res = request.GET, None
    p = request.user.profile if request.user.is_authenticated else None
    form = {'state': g.get('state', p.state if p else ''), 'district': g.get('district', p.district if p else ''),
            'qty': g.get('qty', '20'), 'cost': g.get('cost', '0'), 'rate': g.get('rate', '25'), 'comm': g.get('comm', '2')}
    if g.get('commodity'):
        try:
            c = Commodity.objects.get(pk=g['commodity'])
            qty, cost, rate, comm = (float(form[k] or 0) for k in ('qty', 'cost', 'rate', 'comm'))
        except (ValueError, Commodity.DoesNotExist):
            c = None
            messages.error(request, 'Please enter valid numbers.')
        if c:
            rows = []
            for e in latest_rates().filter(commodity=c):
                same_d = e.market.district.lower() == form['district'].strip().lower()
                same_s = e.market.state.lower() == form['state'].strip().lower()
                dist = 25 if same_d else 150 if same_s else 600
                gross = qty * e.modal_price
                transport, commission = qty * rate * dist / 100, gross * comm / 100
                rows.append({'e': e, 'dist': dist, 'gross': round(gross), 'transport': round(transport),
                             'commission': round(commission), 'net': round(gross - transport - commission - cost)})
            rows.sort(key=lambda r: -r['net'])
            res = {'c': c, 'rows': rows, 'best': rows[0] if rows else None, 'qty': qty,
                   'gain': (rows[0]['net'] - rows[-1]['net']) if rows else 0}
    return render(request, 'calculator.html', {'commodities': Commodity.objects.all(), 'f': form, 'sel': g.get('commodity'), 'res': res})


@login_required
def report_price(request):
    form = PriceForm(request.POST or None, initial={'date': timezone.localdate()})
    if form.is_valid():
        e = form.save(commit=False)
        e.reported_by, e.verified = request.user, request.user.is_staff
        e.save()
        messages.success(request, 'Thanks! Your price report is live and marked unverified until reviewed.')
        return redirect('commodity', e.commodity_id)
    return form_page(request, form, 'Report a mandi price', 'Help others discover fair prices. Use today’s rates in ₹ per quintal.', 'Submit price')


# ---------- dashboard ----------
@login_required
def dashboard(request):
    p = request.user.profile
    ctx = {'p': p, 'movers': movers(4), 'alerts': request.user.alerts.filter(active=True).select_related('commodity')[:4]}
    if p.role == 'farmer':
        offers = Offer.objects.filter(listing__farmer=request.user).select_related('listing__commodity', 'buyer')
        ls = request.user.listings.select_related('commodity')
        done = offers.filter(status='accepted')
        ctx.update(kpis=[('Active listings', ls.filter(status='open').count()), ('Offers waiting', offers.filter(status='pending').count()),
                         ('Deals closed', done.count()), ('Sales value', '₹ {:,}'.format(sum(o.total for o in done)))],
                   listings=ls[:5], offers=offers.filter(status='pending')[:5])
    else:
        offers = request.user.offers_made.select_related('listing__commodity', 'listing__farmer')
        done = offers.filter(status='accepted')
        ctx.update(kpis=[('Offers sent', offers.count()), ('Awaiting reply', offers.filter(status='pending').count()),
                         ('Deals closed', done.count()), ('Purchases', '₹ {:,}'.format(sum(o.total for o in done)))],
                   offers=offers[:5], fresh=Listing.objects.filter(status='open')[:4])
    return render(request, 'dashboard.html', ctx)


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user.profile)
    if form.is_valid():
        form.save()
        messages.success(request, 'Profile updated.')
        return redirect('dashboard')
    return form_page(request, form, 'Your profile', f'{request.user.username} · {request.user.profile.get_role_display()}', 'Save profile')


# ---------- marketplace ----------
def listings(request):
    g = request.GET
    qs = Listing.objects.filter(status='open').select_related('commodity', 'farmer')
    if g.get('commodity'):
        qs = qs.filter(commodity_id=g['commodity'])
    if g.get('state'):
        qs = qs.filter(state__icontains=g['state'])
    qs = qs.order_by({'cheap': 'ask_price', 'qty': '-quantity'}.get(g.get('sort'), '-created'))
    return render(request, 'listings.html', {'rows': qs, 'commodities': Commodity.objects.all(), 'g': g})


def listing_detail(request, pk):
    l = get_object_or_404(Listing.objects.select_related('commodity', 'farmer__profile'), pk=pk)
    form = None
    if request.user.is_authenticated and request.user.profile.role == 'buyer' and l.status == 'open':
        form = OfferForm(request.POST or None, initial={'price': l.ask_price, 'quantity': l.quantity})
        if request.method == 'POST' and form.is_valid():
            o = form.save(commit=False)
            if o.quantity > l.quantity:
                form.add_error('quantity', f'Only {l.quantity} quintals are available.')
            else:
                o.listing, o.buyer = l, request.user
                o.save()
                notify(l.farmer, f'New offer of ₹{o.price}/q for {o.quantity}q of {l.commodity.name} from {request.user.username}', '/offers/')
                messages.success(request, 'Offer sent to the farmer. You will be notified when they reply.')
                return redirect('offers')
    elif request.method == 'POST':
        messages.error(request, 'Only logged-in buyers can make offers.')
    return render(request, 'listing_detail.html', {'l': l, 'form': form, 'mine': l.farmer_id == request.user.id,
                                                    'n_offers': l.offers.filter(status='pending').count()})


@role_required('farmer')
def listing_new(request):
    p = request.user.profile
    form = ListingForm(request.POST or None, initial={'state': p.state, 'district': p.district})
    if form.is_valid():
        l = form.save(commit=False)
        l.farmer = request.user
        l.save()
        messages.success(request, 'Your listing is live in the marketplace.')
        return redirect('listing_detail', l.pk)
    return form_page(request, form, 'List your produce', 'Check today’s market rate first so buyers see a fair ask.', 'Publish listing')


@role_required('farmer')
def listing_edit(request, pk):
    l = get_object_or_404(Listing, pk=pk, farmer=request.user)
    form = ListingForm(request.POST or None, instance=l)
    if form.is_valid():
        form.save()
        messages.success(request, 'Listing updated.')
        return redirect('listing_detail', pk)
    return form_page(request, form, 'Edit listing', '', 'Save changes')


@require_POST
@role_required('farmer')
def listing_close(request, pk):
    l = get_object_or_404(Listing, pk=pk, farmer=request.user)
    l.status = 'closed'
    l.save()
    messages.success(request, 'Listing closed.')
    return redirect('dashboard')


@login_required
def offers(request):
    if request.user.profile.role == 'farmer':
        qs = Offer.objects.filter(listing__farmer=request.user)
    else:
        qs = request.user.offers_made.all()
    return render(request, 'offers.html', {'rows': qs.select_related('listing__commodity', 'listing__farmer', 'buyer')})


@require_POST
@login_required
def offer_action(request, pk, action):
    o = get_object_or_404(Offer.objects.select_related('listing__commodity'), pk=pk)
    l = o.listing
    if o.status != 'pending':
        messages.error(request, 'This offer has already been settled.')
    elif action == 'withdraw' and o.buyer == request.user:
        o.status = 'withdrawn'; o.save()
        notify(l.farmer, f'{o.buyer.username} withdrew an offer on your {l.commodity.name}', '/offers/')
        messages.success(request, 'Offer withdrawn.')
    elif action in ('accept', 'reject') and l.farmer == request.user:
        if action == 'accept':
            if o.quantity > l.quantity:
                messages.error(request, 'Not enough quantity left for this offer.')
                return redirect('offers')
            o.status = 'accepted'
            l.quantity -= o.quantity
            if l.quantity <= 0:
                l.status = 'sold'
            l.save()
            notify(o.buyer, f'Deal! {l.farmer.username} accepted ₹{o.price}/q for {o.quantity}q of {l.commodity.name}. Phone: {l.farmer.profile.phone or "not shared"}', '/offers/')
        else:
            o.status = 'rejected'
            notify(o.buyer, f'Your offer on {l.commodity.name} was declined', '/offers/')
        o.save()
        messages.success(request, f'Offer {o.status}.')
    else:
        messages.error(request, 'You cannot do that.')
    return redirect('offers')


# ---------- alerts & notifications ----------
@login_required
def alerts(request):
    form = AlertForm(request.POST or None, initial={'commodity': request.GET.get('commodity')})
    if form.is_valid():
        a = form.save(commit=False)
        a.user = request.user
        a.save()
        messages.success(request, 'Alert created. We will notify you when the price crosses it.')
        return redirect('alerts')
    return render(request, 'alerts.html', {'form': form, 'rows': request.user.alerts.select_related('commodity')})


@require_POST
@login_required
def alert_action(request, pk, action):
    a = get_object_or_404(Alert, pk=pk, user=request.user)
    if action == 'delete':
        a.delete()
    else:
        a.active = not a.active
        a.save()
    return redirect('alerts')


@login_required
def notifications(request):
    rows = list(request.user.notifications.all()[:50])
    request.user.notifications.filter(read=False).update(read=True)
    return render(request, 'notifications.html', {'rows': rows, 'unread_count': 0})
