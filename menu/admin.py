from django.contrib import admin
from .models import BuyerProfile, SellerProfile, Food,Order, OrderItem
# Register your models here.
admin.site.register(BuyerProfile)
admin.site.register(SellerProfile)
admin.site.register(Food)
admin.site.register(Order)
admin.site.register(OrderItem)

