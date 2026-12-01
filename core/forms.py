from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from .models import Alert, Listing, Offer, PriceEntry, Profile

DATE = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


class Styled:
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'input')


class LoginForm(Styled, AuthenticationForm):
    pass


class RegisterForm(Styled, UserCreationForm):
    email = forms.EmailField(required=False)
    role = forms.ChoiceField(choices=Profile.ROLES, label='I am a')
    phone = forms.CharField(max_length=15, required=False)
    state = forms.CharField(max_length=60)
    district = forms.CharField(max_length=60)

    class Meta:
        model = User
        fields = ('username', 'email')

    def save(self, commit=True):
        user = super().save(commit)
        p = user.profile
        p.role, p.phone = self.cleaned_data['role'], self.cleaned_data['phone']
        p.state, p.district = self.cleaned_data['state'], self.cleaned_data['district']
        p.save()
        return user


class ProfileForm(Styled, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('phone', 'state', 'district')


class ListingForm(Styled, forms.ModelForm):
    class Meta:
        model = Listing
        fields = ('commodity', 'quantity', 'ask_price', 'grade', 'state', 'district', 'available_from', 'description')
        widgets = {'available_from': DATE, 'description': forms.Textarea(attrs={'rows': 3})}


class OfferForm(Styled, forms.ModelForm):
    class Meta:
        model = Offer
        fields = ('price', 'quantity', 'message')


class PriceForm(Styled, forms.ModelForm):
    class Meta:
        model = PriceEntry
        fields = ('commodity', 'market', 'date', 'min_price', 'modal_price', 'max_price')
        widgets = {'date': DATE}

    def clean(self):
        d = super().clean()
        lo, mo, hi = d.get('min_price'), d.get('modal_price'), d.get('max_price')
        if None not in (lo, mo, hi) and not lo <= mo <= hi:
            raise forms.ValidationError('Prices must follow: minimum ≤ modal ≤ maximum.')
        return d


class AlertForm(Styled, forms.ModelForm):
    class Meta:
        model = Alert
        fields = ('commodity', 'condition', 'price')
