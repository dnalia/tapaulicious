from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),
    path('buyer/', views.buyer, name='buyer'),
    path('buyer-dashboard/', views.buyer_dashboard, name='buyer_dashboard'),
    path('buyer-profile/', views.buyer_profile, name='buyer_profile'),
    path('buyer-logout/', views.buyer_logout, name='buyer_logout'),
    path('shop/<int:seller_id>/', views.seller_shop, name='seller_shop'),
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/add/<int:food_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:food_id>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:food_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('buyer/meal_plan', views.meal_plan, name='meal_plan'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('my-orders/<int:order_id>/', views.order_details, name='order_details'),
    path('my-orders/<int:order_id>/receipt/', views.order_receipt, name='order_receipt'),
    path('buyer-location/', views.save_buyer_location, name='save_buyer_location'),
    path('buyer-chat/', views.buyer_chat, name='buyer_chat'),
    path('buyer-profile/delete/', views.delete_buyer_account, name='delete_buyer_account'),
    
    #seller
    path('seller/', views.seller, name='seller'),
    path('seller-login/', views.seller_login, name='seller_login'),
    path('seller-dashboard/', views.seller_dashboard, name='seller_dashboard'),
    path('seller/add-food/', views.seller_addfood, name='seller_addfood'),
    path('seller/profile/', views.seller_shop_profile, name='seller_shop_profile'),
    path('seller/foods/', views.seller_foods, name='seller_foods'),
    path('seller/foods/<int:pk>/edit/', views.seller_editfood, name='seller_editfood'),
    path('seller/foods/<int:pk>/delete/', views.seller_deletefood, name='seller_deletefood'),
    path('seller/notifications/', views.seller_notifications, name='seller_notifications'),
    path('seller/upload-qr/', views.upload_payment_qr, name='upload_payment_qr'),
    path('seller/orders/', views.seller_orders, name='seller_orders'),
    path('seller/orders/<int:order_id>/verify-payment/', views.verify_payment, name='verify_payment'),
    path('seller/meal-plans/', views.seller_meal_plans, name='seller_meal_plans'),
    path('seller/meal-plans/add/', views.seller_add_meal_plan, name='seller_add_meal_plan'),
    path('seller/meal-plans/<int:pk>/edit/', views.seller_add_meal_plan, name='seller_edit_meal_plan'),
    path('seller/meal-plans/subscribers/', views.seller_meal_plan_subscribers, name='seller_meal_plan_subscribers'),

    #buyer meal plan subscriptions
    path('meal-plans/', views.buyer_meal_plans, name='buyer_meal_plans'),
    path('meal-plans/<int:plan_id>/subscribe/', views.subscribe_meal_plan, name='subscribe_meal_plan'),
    path('meal-plans/<int:plan_id>/unsubscribe/', views.unsubscribe_meal_plan, name='unsubscribe_meal_plan'),
    path('meal-plans/payment/<int:payment_id>/', views.meal_plan_payment, name='meal_plan_payment'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)