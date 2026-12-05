from django.shortcuts import render, redirect ,get_object_or_404
from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import BuyerSignupForm, SellerSignupForm, FoodForm, SellerProfileForm
from .models import BuyerProfile
from .models import SellerProfile, Food, BuyerProfile, Order, OrderItem
from decimal import Decimal
from django.db import transaction
from django.db.models import F
from functools import wraps

def seller_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):

        seller_profile = SellerProfile.objects.filter(
            user=request.user
        ).first()

        if seller_profile is None:
            return redirect('seller_login')

        request.seller = seller_profile

        return view(request, *args, **kwargs)

    return login_required(
        login_url='seller_login'
    )(wrapper)

# Create your views here.
#ADD FOOD TO CART

# ADD FOOD TO CART
@login_required(login_url='buyer')
def add_to_cart(request, food_id):

    if request.method == 'POST':

        food = get_object_or_404(Food, id=food_id)

        cart = request.session.get('cart', {})
        food_id = str(food.id)

        current_quantity = cart.get(food_id, 0)

        if food.quantity <= 0:
            messages.error(request, 'Sorry, this food is out of stock.')

        elif current_quantity + 1 > food.quantity:
            messages.warning(request, 'You have reached the available stock limit.')

        else:
            cart[food_id] = current_quantity + 1
            request.session['cart'] = cart
            request.session.modified = True

            messages.success(request, f'{food.food_name} added to your cart!')

    return redirect('buyer_dashboard')

#VIEW SHOPPING CART 
# VIEW SHOPPING CART
@login_required(login_url='buyer')
def view_cart(request):

    cart = request.session.get('cart', {})
    cart_items = []
    total_price = Decimal('0.00')

    for food_id, quantity in cart.items():

        food = Food.objects.filter(id=food_id).first()

        if food is None or food.quantity <= 0:
            continue

        quantity = min(int(quantity), food.quantity)

        if quantity <= 0:
            continue

        subtotal = food.price * quantity
        total_price += subtotal

        cart_items.append({
            'food': food,
            'quantity': quantity,
            'subtotal': subtotal
        })

    return render(request, 'menu/cart.html', {
        'cart_items': cart_items,
        'total_price': total_price
    })


# UPDATE CART QUANTITY
@login_required(login_url='buyer')
def update_cart(request, food_id):

    if request.method == 'POST':

        cart = request.session.get('cart', {})
        food = get_object_or_404(Food, id=food_id)

        quantity = int(request.POST.get('quantity', 1))

        if quantity <= 0:
            cart.pop(str(food_id), None)

        elif quantity > food.quantity:
            messages.warning(
                request,
                f'Only {food.quantity} units available.'
            )
            cart[str(food_id)] = food.quantity

        else:
            cart[str(food_id)] = quantity

        request.session['cart'] = cart
        request.session.modified = True

    return redirect('view_cart')


# REMOVE FOOD FROM CART
@login_required(login_url='buyer')
def remove_from_cart(request, food_id):

    if request.method == 'POST':

        cart = request.session.get('cart', {})

        cart.pop(str(food_id), None)

        request.session['cart'] = cart
        request.session.modified = True

        messages.success(request, 'Food removed from your cart.')

    return redirect('view_cart')


def home(request):
    return render(request, 'menu/home.html')

"""def buyer_profile(request):
    return render (request, 'menu/buyer_profile.html   ')"""

def meal_plan(request):

    if request.user.is_authenticated:
        if BuyerProfile.objects.filter(user=request.user).exists():
            return redirect('buyer_dashboard')

    form = BuyerSignupForm()
    active_tab = 'login' if request.GET.get('login') == '1' else 'signup'

    if request.method == 'POST':

        # BUYER SIGNUP
        if request.POST.get('form_type') == 'signup':
            form = BuyerSignupForm(request.POST)

            if form.is_valid():
                form.save()
                messages.success(request, 'Account created successfully! Please log in.')
                return redirect('/buyer/meal_plan?login=1')

            active_tab = 'signup'

        # BUYER LOGIN
        elif request.POST.get('form_type') == 'login':
            username = request.POST.get('username')
            password = request.POST.get('password')

            user = authenticate(request, username=username, password=password)

            if user is not None and BuyerProfile.objects.filter(user=user).exists():
                login(request, user)
                return redirect('buyer_dashboard')

            return render(request, 'menu/meal_plan.html', {
                'form': form,
                'active_tab': 'login',
                'login_error': 'Invalid buyer username or password.'
            })

    return render(request, 'menu/meal_plan.html', {
        'form': form,
        'active_tab': active_tab,
        'signup_open': request.method == 'POST' and active_tab == 'signup'
    })


def buyer(request):

    if request.user.is_authenticated:
        if BuyerProfile.objects.filter(user=request.user).exists():
            return redirect('buyer_dashboard')

    form = BuyerSignupForm()
    active_tab = 'login' if request.GET.get('login') == '1' else 'signup'

    if request.method == 'POST':

        # BUYER SIGNUP
        if request.POST.get('form_type') == 'signup':
            form = BuyerSignupForm(request.POST)

            if form.is_valid():
                form.save()
                messages.success(request, 'Account created successfully! Please log in.')
                return redirect('/buyer/?login=1')

            active_tab = 'signup'

        # BUYER LOGIN
        elif request.POST.get('form_type') == 'login':
            username = request.POST.get('username')
            password = request.POST.get('password')

            user = authenticate(request, username=username, password=password)

            if user is not None and BuyerProfile.objects.filter(user=user).exists():
                login(request, user)
                return redirect('buyer_dashboard')

            return render(request, 'menu/buyer.html', {
                'form': form,
                'active_tab': 'login',
                'login_error': 'Invalid buyer username or password.'
            })

    return render(request, 'menu/buyer.html', {
        'form': form,
        'active_tab': active_tab,
        'signup_open': request.method == 'POST' and active_tab == 'signup'
    })


#BUYER DASHBOARD
@login_required(login_url='buyer')
def buyer_dashboard(request):

    buyer_profile = BuyerProfile.objects.filter(
        user=request.user
    ).first()

    if buyer_profile is None:
        return redirect('buyer')

    foods = Food.objects.select_related('seller').filter(
        quantity__gt=0
    ).order_by('-date_added')

    return render(request, 'menu/buyer_dashboard.html', {
        'buyer_profile': buyer_profile,
        'foods': foods
    })


# BUYER PROFILE
@login_required(login_url='buyer')
def buyer_profile(request):

    profile = BuyerProfile.objects.filter(
        user=request.user
    ).first()

    if profile is None:
        return redirect('buyer')

    return render(request, 'menu/buyer_profile.html', {
        'buyer_profile': profile
    })

# BUYER LOGOUT
@login_required(login_url='buyer')
def buyer_logout(request):

    if request.method == 'POST':
        logout(request)
        return redirect('buyer')

    return redirect('buyer_dashboard')

def seller(request):
    return render(request, 'menu/seller.html')


def seller_login(request):

    if request.method == 'POST':

        # SELLER SIGN UP
        if request.POST.get('form_type') == 'signup':

            form = SellerSignupForm(request.POST)

            if form.is_valid():
                user = form.save()

                login(request, user)

                return redirect('seller_dashboard')

            return render(request, 'menu/seller_login.html', {
                'signup_form': form,
                'active_tab': 'signup'
            })

        # SELLER LOG IN
        elif request.POST.get('form_type') == 'login':

            username = request.POST.get('username')
            password = request.POST.get('password')

            user = authenticate(
                request,
                username=username,
                password=password
            )

            if user is not None:

                if SellerProfile.objects.filter(user=user).exists():

                    login(request, user)

                    return redirect('seller_dashboard')

            return render(request, 'menu/seller_login.html', {
                'login_error': 'Invalid seller username or password.',
                'active_tab': 'login'
            })

    return render(request, 'menu/seller_login.html')


# CHECKOUT
@login_required(login_url='buyer')
def checkout(request):

    buyer_profile = BuyerProfile.objects.filter(
        user=request.user
    ).first()

    if buyer_profile is None:
        return redirect('buyer')

    cart = request.session.get('cart', {})

    if not cart:
        messages.warning(request, 'Your cart is empty.')
        return redirect('view_cart')

    if request.method == 'POST':

        delivery_address = request.POST.get(
            'delivery_address', ''
        ).strip()

        if not delivery_address:
            messages.error(request, 'Please enter your delivery address.')
            return redirect('checkout')

        try:
            with transaction.atomic():

                # Check all food items and stock first
                order_foods = []
                total_price = Decimal('0.00')

                for food_id, quantity in cart.items():

                    food = Food.objects.select_for_update().filter(
                        id=food_id
                    ).first()

                    if food is None:
                        raise ValueError(
                            'One of the food items is no longer available.'
                        )

                    quantity = int(quantity)

                    if quantity <= 0 or food.quantity < quantity:
                        raise ValueError(
                            f'Not enough stock for {food.food_name}.'
                        )

                    subtotal = food.price * quantity
                    total_price += subtotal

                    order_foods.append({
                        'food': food,
                        'quantity': quantity,
                        'subtotal': subtotal
                    })

                # Create the main order
                order = Order.objects.create(
                    buyer=buyer_profile,
                    delivery_address=delivery_address,
                    payment_method='COD',
                    status='Pending',
                    total_price=total_price
                )

                # Create order items and reduce stock
                for item in order_foods:

                    food = item['food']
                    quantity = item['quantity']

                    OrderItem.objects.create(
                        order=order,
                        food=food,
                        food_name=food.food_name,
                        seller_name=food.seller.shop_name,
                        price=food.price,
                        quantity=quantity
                    )

                    updated = Food.objects.filter(
                        id=food.id,
                        quantity__gte=quantity
                    ).update(
                        quantity=F('quantity') - quantity
                    )

                    if updated == 0:
                        raise ValueError(
                            f'Not enough stock for {food.food_name}.'
                        )

            # Clear cart only after successful order
            request.session['cart'] = {}
            request.session.modified = True

            messages.success(
                request,
                f'Order #{order.id} placed successfully!'
            )

            return redirect('buyer_dashboard')

        except (ValueError, TypeError):
            messages.error(
                request,
                'Unable to place your order. Please check your cart and stock.'
            )
            return redirect('view_cart')

    # Prepare checkout page
    checkout_items = []
    total_price = Decimal('0.00')

    for food_id, quantity in cart.items():

        food = Food.objects.filter(id=food_id).first()

        if food is None:
            continue

        quantity = int(quantity)

        subtotal = food.price * quantity
        total_price += subtotal

        checkout_items.append({
            'food': food,
            'quantity': quantity,
            'subtotal': subtotal
        })

    if not checkout_items:
        messages.warning(request, 'Your cart has no available food items.')
        return redirect('view_cart')

    return render(request, 'menu/checkout.html', {
        'checkout_items': checkout_items,
        'total_price': total_price,
        'buyer_profile': buyer_profile
    })

@seller_required
def seller_dashboard(request):
    foods = request.seller.foods.order_by('-date_added')

    return render(request, 'menu/seller_dashboard.html', {
        'seller_profile': request.seller,
        'food_count': foods.count(),
        'recent_foods': foods[:4],
    })

@seller_required
def seller_addfood(request):
    form = FoodForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        food = form.save(commit=False)
        food.seller = request.seller
        food.save()

        return redirect('seller_dashboard')

    return render(request, 'menu/seller_addfood.html', {'form': form})

@seller_required
def seller_shop_profile(request):
    form = SellerProfileForm(request.POST or None, instance=request.seller)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Shop profile updated!')
        return redirect('seller_shop_profile')
    return render(request, 'menu/seller_shop_profile.html', {'form': form})

@seller_required
def seller_addfood(request):
    form = FoodForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        food = form.save(commit=False)
        food.seller = request.seller
        food.save()
        messages.success(request, f'"{food.food_name}" was added to your listings!')
        return redirect('seller_foods')
    return render(request, 'menu/seller_addfood.html', {'form': form})

@seller_required
def seller_editfood(request, pk):
    food = get_object_or_404(Food, pk=pk, seller=request.seller)
    form = FoodForm(request.POST or None, request.FILES or None, instance=food)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'"{food.food_name}" was updated!')
        return redirect('seller_foods')
    return render(request, 'menu/seller_addfood.html', {'form': form, 'food': food})

@seller_required
def seller_deletefood(request, pk):
    food = get_object_or_404(Food, pk=pk, seller=request.seller)
    if request.method == 'POST':
        name = food.food_name
        food.delete()
        messages.success(request, f'"{name}" was deleted.')
    return redirect('seller_foods')

@seller_required
def seller_foods(request):
    return render(request, 'menu/seller_food.html', {
        'foods': request.seller.foods.order_by('-date_added')
    })