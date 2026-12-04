from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class BuyerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    delivery_address = models.TextField()

    def __str__(self):
        return self.user.username

class SellerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    shop_name = models.CharField(max_length=100)
    food_category = models.CharField(max_length=100)
    business_description = models.TextField()
    pickup_address = models.TextField()

    def __str__(self):
        return self.shop_name

class Food(models.Model):

    CATEGORY_CHOICES = [
        ('Main Dishes', 'Main Dishes'),
        ('Snacks', 'Snacks'),
        ('Desserts', 'Desserts'),
        ('Drinks', 'Drinks'),
        ('Baked Goods', 'Baked Goods'),
        ('Others', 'Others'),
    ]

    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.CASCADE,
        related_name='foods'
    )

    food_name = models.CharField(max_length=150)
    description = models.TextField()
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES
    )

    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    image = models.ImageField(
        upload_to='food_images/',
        blank=True,
        null=True
    )

    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.food_name
