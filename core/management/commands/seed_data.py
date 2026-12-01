import math
import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Alert, Commodity, Listing, Market, Offer, PriceEntry

CROPS = [  # name, category, emoji, base price ₹/q, MSP
    ('Wheat', 'Cereals', '🌾', 2500, 2425), ('Paddy', 'Cereals', '🌾', 2450, 2369), ('Maize', 'Cereals', '🌽', 2300, 2400),
    ('Cotton', 'Cash crops', '☁️', 7400, 7710), ('Soybean', 'Oilseeds', '🫘', 5100, 5328), ('Mustard', 'Oilseeds', '🌼', 6300, 6200),
    ('Chickpea', 'Pulses', '🫛', 5900, 5650), ('Tur (Arhar)', 'Pulses', '🫛', 7600, 8000), ('Potato', 'Vegetables', '🥔', 1800, None),
    ('Onion', 'Vegetables', '🧅', 2200, None), ('Tomato', 'Vegetables', '🍅', 2600, None), ('Turmeric', 'Spices', '🟡', 13000, None)]
MARKETS = [('Jalandhar Mandi', 'Punjab', 'Jalandhar'), ('Ludhiana Grain Market', 'Punjab', 'Ludhiana'), ('Karnal Mandi', 'Haryana', 'Karnal'),
           ('Azadpur Mandi', 'Delhi', 'North Delhi'), ('Indore Mandi', 'Madhya Pradesh', 'Indore'), ('Lasalgaon Mandi', 'Maharashtra', 'Nashik'),
           ('Guntur Yard', 'Andhra Pradesh', 'Guntur'), ('Kota Mandi', 'Rajasthan', 'Kota')]


class Command(BaseCommand):
    help = 'Load demo data (crops, mandis, 45 days of prices, users, listings)'

    def handle(self, *a, **k):
        rnd, today = random.Random(7), timezone.localdate()
        mk = [Market.objects.get_or_create(name=n, state=s, district=d)[0] for n, s, d in MARKETS]
        factors = {m.id: rnd.uniform(0.94, 1.07) for m in mk}
        rows = []
        for name, cat, em, base, msp in CROPS:
            c, _ = Commodity.objects.update_or_create(name=name, defaults={'category': cat, 'emoji': em, 'msp': msp})
            phase = rnd.uniform(0, 6)
            for m in mk:
                for i in range(45, -1, -1):
                    day = today - timedelta(days=i)
                    wave = 1 + 0.06 * math.sin((45 - i) / 7 + phase) + 0.0012 * (45 - i) * rnd.choice([1, 1, -1]) * 0.3
                    modal = round(base * factors[m.id] * wave * rnd.uniform(0.985, 1.015))
                    rows.append(PriceEntry(commodity=c, market=m, date=day, modal_price=modal,
                                           min_price=round(modal * 0.93), max_price=round(modal * 1.07)))
        PriceEntry.objects.bulk_create(rows, ignore_conflicts=True)

        def user(name, pw, role, state, dist, phone, **kw):
            u, new = User.objects.get_or_create(username=name, defaults=kw)
            if new:
                u.set_password(pw); u.save()
            p = u.profile; p.role, p.state, p.district, p.phone = role, state, dist, phone; p.save()
            return u
        user('admin', 'admin123', 'farmer', 'Punjab', 'Jalandhar', '', is_staff=True, is_superuser=True)
        f1 = user('farmer1', 'farmer123', 'farmer', 'Punjab', 'Jalandhar', '9876500001')
        f2 = user('farmer2', 'farmer123', 'farmer', 'Madhya Pradesh', 'Indore', '9876500002')
        b1 = user('buyer1', 'buyer123', 'buyer', 'Delhi', 'North Delhi', '9876500003')
        if not Listing.objects.exists():
            g = lambda n: Commodity.objects.get(name=n)
            specs = [(f1, 'Wheat', 120, 2540, 'A'), (f1, 'Paddy', 300, 2380, 'B'), (f1, 'Potato', 80, 1950, 'B'),
                     (f2, 'Soybean', 200, 5200, 'A'), (f2, 'Chickpea', 90, 5800, 'A'), (f2, 'Onion', 150, 2100, 'B'),
                     (f1, 'Mustard', 60, 6450, 'A'), (f2, 'Maize', 250, 2250, 'C')]
            ls = [Listing.objects.create(farmer=f, commodity=g(n), quantity=q, ask_price=p, grade=gr, state=f.profile.state,
                                         district=f.profile.district, description='Freshly harvested, cleaned and bagged. Moisture within mandi norms.')
                  for f, n, q, p, gr in specs]
            Offer.objects.create(listing=ls[0], buyer=b1, price=2500, quantity=40, message='Can pick up this week.')
            Offer.objects.create(listing=ls[3], buyer=b1, price=5150, quantity=60, message='Regular buyer, quick payment.')
        Alert.objects.get_or_create(user=f1, commodity=Commodity.objects.get(name='Wheat'), condition='above', price=2600)
        Alert.objects.get_or_create(user=b1, commodity=Commodity.objects.get(name='Onion'), condition='below', price=2000)
        self.stdout.write(self.style.SUCCESS('Demo data ready. Logins: farmer1/farmer123, buyer1/buyer123, admin/admin123'))
