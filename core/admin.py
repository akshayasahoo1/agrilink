from django.contrib import admin
from .models import *

admin.site.register(Profile)
admin.site.register(Market)
admin.site.register(Notification)


@admin.register(Commodity)
class CommodityAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'msp'); list_filter = ('category',); search_fields = ('name',)


@admin.register(PriceEntry)
class PriceAdmin(admin.ModelAdmin):
    list_display = ('commodity', 'market', 'date', 'modal_price', 'verified'); list_filter = ('verified', 'commodity', 'market'); date_hierarchy = 'date'


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('commodity', 'farmer', 'quantity', 'ask_price', 'status'); list_filter = ('status', 'commodity')


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ('listing', 'buyer', 'price', 'quantity', 'status'); list_filter = ('status',)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('user', 'commodity', 'condition', 'price', 'active')
