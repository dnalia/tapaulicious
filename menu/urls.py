from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('buyer/', views.buyer, name='buyer'),
    path('seller/', views.seller, name='seller'),
    path('seller-login/', views.seller_login, name='seller_login'),
    path('seller-dashboard/', views.seller_dashboard, name='seller_dashboard'),
    path('seller/add-food/', views.seller_addfood, name='seller_addfood'),
]