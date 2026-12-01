from django.contrib.auth.models import User
from django.db import models
from django.db.models import Avg, Max
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone


class Profile(models.Model):
    ROLES = [('farmer', 'Farmer'), ('buyer', 'Buyer / Trader')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLES, default='farmer')
    phone = models.CharField(max_length=15, blank=True)
    state = models.CharField(max_length=60, blank=True)
    district = models.CharField(max_length=60, blank=True)

    def __str__(self):
        return f'{self.user.username} ({self.role})'


@receiver(post_save, sender=User)
def make_profile(sender, instance, created, **kw):
    if created:
        Profile.objects.get_or_create(user=instance)


class Commodity(models.Model):
    CATEGORIES = [('Cereals', 'Cereals'), ('Pulses', 'Pulses'), ('Oilseeds', 'Oilseeds'),
                  ('Vegetables', 'Vegetables'), ('Cash crops', 'Cash crops'), ('Spices', 'Spices')]
    name = models.CharField(max_length=60, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    emoji = models.CharField(max_length=4, default='🌾')
    msp = models.PositiveIntegerField('MSP (₹/quintal)', null=True, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'commodities'

    def __str__(self):
        return self.name

    def current_price(self):
        d = self.prices.aggregate(d=Max('date'))['d']
        if not d:
            return None
        return round(self.prices.filter(date=d).aggregate(a=Avg('modal_price'))['a'])


class Market(models.Model):
    name = models.CharField(max_length=80)
    state = models.CharField(max_length=60)
    district = models.CharField(max_length=60)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name}, {self.state}'


class PriceEntry(models.Model):
    commodity = models.ForeignKey(Commodity, on_delete=models.CASCADE, related_name='prices')
    market = models.ForeignKey(Market, on_delete=models.CASCADE, related_name='prices')
    date = models.DateField(default=timezone.localdate)
    min_price = models.PositiveIntegerField('Minimum (₹/q)')
    max_price = models.PositiveIntegerField('Maximum (₹/q)')
    modal_price = models.PositiveIntegerField('Modal / most common (₹/q)')
    reported_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    verified = models.BooleanField(default=True)

    class Meta:
        unique_together = ('commodity', 'market', 'date')
        ordering = ['-date']
        verbose_name_plural = 'price entries'

    def __str__(self):
        return f'{self.commodity} @ {self.market.name} {self.date}: ₹{self.modal_price}'

    def save(self, *a, **k):
        super().save(*a, **k)
        for al in Alert.objects.filter(commodity=self.commodity, active=True).select_related('user'):
            hit = self.modal_price >= al.price if al.condition == 'above' else self.modal_price <= al.price
            if hit:
                notify(al.user, f'{self.commodity.name} is ₹{self.modal_price}/q at {self.market.name} '
                                f'({al.get_condition_display().lower()} your ₹{al.price} alert)',
                       reverse('commodity', args=[self.commodity_id]))


class Listing(models.Model):
    GRADES = [('A', 'Grade A – premium'), ('B', 'Grade B – standard'), ('C', 'Grade C – economy')]
    STATUS = [('open', 'Open'), ('sold', 'Sold out'), ('closed', 'Closed')]
    farmer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='listings')
    commodity = models.ForeignKey(Commodity, on_delete=models.PROTECT)
    quantity = models.DecimalField('Quantity (quintals)', max_digits=10, decimal_places=2)
    ask_price = models.PositiveIntegerField('Asking price (₹/quintal)')
    grade = models.CharField(max_length=1, choices=GRADES, default='B')
    state = models.CharField(max_length=60)
    district = models.CharField(max_length=60)
    available_from = models.DateField(default=timezone.localdate)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default='open')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f'{self.commodity} – {self.quantity}q by {self.farmer.username}'

    @property
    def market_price(self):
        return self.commodity.current_price()

    @property
    def gap(self):
        mp = self.market_price
        return round((self.ask_price - mp) / mp * 100, 1) if mp else None


class Offer(models.Model):
    STATUS = [('pending', 'Pending'), ('accepted', 'Accepted'), ('rejected', 'Rejected'), ('withdrawn', 'Withdrawn')]
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='offers')
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='offers_made')
    price = models.PositiveIntegerField('Your price (₹/quintal)')
    quantity = models.DecimalField('Quantity (quintals)', max_digits=10, decimal_places=2)
    message = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default='pending')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    @property
    def total(self):
        return round(self.price * self.quantity)


class Alert(models.Model):
    CONDITIONS = [('above', 'Rises above'), ('below', 'Falls below')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    commodity = models.ForeignKey(Commodity, on_delete=models.CASCADE)
    condition = models.CharField(max_length=5, choices=CONDITIONS, default='above')
    price = models.PositiveIntegerField('Price (₹/quintal)')
    active = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=200, blank=True)
    read = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']


def notify(user, message, link=''):
    Notification.objects.create(user=user, message=message, link=link)
