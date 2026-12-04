from django.contrib import admin
from .models import BuyerProfile, SellerProfile, Food
# Register your models here.
admin.site.register(BuyerProfile)
admin.site.register(SellerProfile)
admin.site.register(Food)