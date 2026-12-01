from django.contrib.auth import views as auth
from django.urls import path

from . import views as v
from .forms import LoginForm

urlpatterns = [
    path('', v.home, name='home'),
    path('register/', v.register, name='register'),
    path('login/', auth.LoginView.as_view(template_name='form.html', authentication_form=LoginForm, extra_context={
        'title': 'Welcome back', 'sub': 'Log in to manage listings, offers and alerts.', 'label': 'Log in',
        'footer': 'New here? <a href="/register/">Create an account</a>'}), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('dashboard/', v.dashboard, name='dashboard'),
    path('profile/', v.profile, name='profile'),
    path('prices/', v.prices, name='prices'),
    path('prices/<int:pk>/', v.commodity, name='commodity'),
    path('api/series/<int:pk>/', v.api_series, name='api_series'),
    path('rates/', v.rates, name='rates'),
    path('rates/report/', v.report_price, name='report_price'),
    path('calculator/', v.calculator, name='calculator'),
    path('market/', v.listings, name='listings'),
    path('market/new/', v.listing_new, name='listing_new'),
    path('market/<int:pk>/', v.listing_detail, name='listing_detail'),
    path('market/<int:pk>/edit/', v.listing_edit, name='listing_edit'),
    path('market/<int:pk>/close/', v.listing_close, name='listing_close'),
    path('offers/', v.offers, name='offers'),
    path('offers/<int:pk>/<str:action>/', v.offer_action, name='offer_action'),
    path('alerts/', v.alerts, name='alerts'),
    path('alerts/<int:pk>/<str:action>/', v.alert_action, name='alert_action'),
    path('notifications/', v.notifications, name='notifications'),
]
