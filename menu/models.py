from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class BuyerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    delivery_address = models.TextField()
    profile_picture = models.ImageField(
        upload_to='buyer_profile/',
        blank=True,
        null=True
    )
    # Last known location, used for the "Near Me" distance sort
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.user.username

class SellerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    shop_name = models.CharField(max_length=100)
    food_category = models.CharField(max_length=100)
    business_description = models.TextField()
    pickup_address = models.TextField()
    # Shop coordinates, captured via the GPS button on the profile page
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    # Seller's QR payment code image (e.g. DuitNow/TnG), shown to buyers at checkout
    payment_qr = models.ImageField(
        upload_to='payment_qr/',
        blank=True,
        null=True
    )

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
    # Ingredients list, used by the AI allergy assistant to answer buyer questions
    ingredients = models.TextField(blank=True, help_text="Comma-separated: rice, egg, peanuts...")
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


class Order(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('COD', 'Cash on Delivery'),
        ('QR', 'QR Payment'),
    ]

    # Payment proof uploaded by the buyer (screenshot of bank/QR app receipt)
    payment_proof = models.ImageField(
        upload_to='payment_proofs/',
        blank=True,
        null=True
    )
    # True once the seller has verified the uploaded payment proof
    payment_verified = models.BooleanField(default=False)

    buyer = models.ForeignKey(
        BuyerProfile,
        on_delete=models.CASCADE,
        related_name='orders'
    )

    delivery_address = models.TextField()
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='COD'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} - {self.buyer.user.username}"


class OrderItem(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
        ('Processing', 'Processing'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )

    food = models.ForeignKey(
        Food,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='order_items'
    )

    food_name = models.CharField(max_length=150)
    seller_name = models.CharField(max_length=100)

    price = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    quantity = models.PositiveIntegerField()

    seller_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    special_instructions = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.food_name


class MealPlan(models.Model):

    DURATION_CHOICES = [
        ('Weekly', 'Weekly'),
        ('Monthly', 'Monthly'),
    ]

    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.CASCADE,
        related_name='meal_plans'
    )

    plan_name = models.CharField(max_length=150)
    description = models.TextField()

    duration = models.CharField(
        max_length=20,
        choices=DURATION_CHOICES
    )

    custom_duration = models.CharField(
        max_length=100,
        blank=True
    )

    menu_details = models.TextField()

    price = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.plan_name


class SellerNotification(models.Model):

    TYPE_CHOICES = [
        ('order', 'Order'),
        ('subscription', 'Subscription'),
    ]

    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    notification_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='order'
    )

    title = models.CharField(max_length=150)
    message = models.TextField()
    link = models.CharField(max_length=200, blank=True)

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.seller.shop_name} - {self.title}"


class MealPlanSubscription(models.Model):

    STATUS_CHOICES = [
        ('Pending Payment', 'Pending Payment'),
        ('Active', 'Active'),
        ('Cancelled', 'Cancelled'),
    ]

    meal_plan = models.ForeignKey(
        MealPlan,
        on_delete=models.CASCADE,
        related_name='subscriptions'
    )

    buyer = models.ForeignKey(
        BuyerProfile,
        on_delete=models.CASCADE,
        related_name='meal_plan_subscriptions'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending Payment'
    )

    subscribed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('meal_plan', 'buyer')

    def __str__(self):
        return f"{self.buyer.user.username} - {self.meal_plan.plan_name}"

class MealPlanPayment(models.Model):

    PAYMENT_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Successful', 'Successful'),
        ('Failed', 'Failed'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('Demo', 'Demo Payment'),
    ]

    subscription = models.ForeignKey(
        MealPlanSubscription,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='Pending'
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='Demo'
    )

    transaction_reference = models.CharField(
        max_length=100,
        unique=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Payment {self.transaction_reference} - {self.payment_status}"