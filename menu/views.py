from django.shortcuts import render, redirect ,get_object_or_404
from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import BuyerSignupForm, SellerSignupForm, FoodForm, SellerProfileForm,BuyerProfileForm
from .models import (
    SellerProfile,
    Food,
    BuyerProfile,
    Order,
    OrderItem,
    MealPlan,
    MealPlanSubscription,
    SellerNotification,
    MealPlanPayment,
)
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from functools import wraps
import uuid

import io
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa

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

        # Optional quantity chosen on the food card (default 1)
        try:
            requested_qty = int(request.POST.get('quantity', 1))
        except (TypeError, ValueError):
            requested_qty = 1
        requested_qty = max(1, requested_qty)

        if food.quantity <= 0:
            messages.error(request, 'Sorry, this food is out of stock.')

        elif current_quantity + requested_qty > food.quantity:
            messages.warning(
                request,
                f'Only {food.quantity} units available for {food.food_name}. '
                f'You already have {current_quantity} in your cart.'
            )

        else:
            cart[food_id] = current_quantity + requested_qty
            request.session['cart'] = cart
            request.session.modified = True

            messages.success(request, (
                f'✅ {food.food_name} added to your cart! '
                f'Go to My Cart to checkout.'
            ))

    return redirect('buyer_dashboard')

#VIEW SHOPPING CART 
# VIEW SHOPPING CART

@login_required(login_url='buyer')
def view_cart(request):

    cart = request.session.get('cart', {})
    cart_notes = request.session.get('cart_notes', {})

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
            'subtotal': subtotal,
            'note': cart_notes.get(str(food_id), '')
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
        cart_notes = request.session.get('cart_notes', {})

        food = get_object_or_404(Food, id=food_id)

        try:
            quantity = int(request.POST.get('quantity', 1))
        except (ValueError, TypeError):
            messages.error(request, 'Please enter a valid quantity.')
            return redirect('view_cart')

        note = request.POST.get('note', '').strip()

        if quantity <= 0:
            cart.pop(str(food_id), None)
            cart_notes.pop(str(food_id), None)

        elif quantity > food.quantity:
            messages.warning(
                request,
                f'Only {food.quantity} units available.'
            )
            cart[str(food_id)] = food.quantity
            cart_notes[str(food_id)] = note

        else:
            cart[str(food_id)] = quantity
            cart_notes[str(food_id)] = note

            messages.success(
                request,
                'Cart quantity and special instructions updated!'
            )

        request.session['cart'] = cart
        request.session['cart_notes'] = cart_notes
        request.session.modified = True

    return redirect('view_cart')



# REMOVE FOOD FROM CART


@login_required(login_url='buyer')
def remove_from_cart(request, food_id):

    if request.method == 'POST':

        cart = request.session.get('cart', {})
        cart_notes = request.session.get('cart_notes', {})

        cart.pop(str(food_id), None)
        cart_notes.pop(str(food_id), None)

        request.session['cart'] = cart
        request.session['cart_notes'] = cart_notes
        request.session.modified = True

        messages.success(request, 'Food removed from your cart.')

    return redirect('view_cart')


def home(request):

    context = {}

    # Logged-in users get a personalised home page
    if request.user.is_authenticated:

        if BuyerProfile.objects.filter(user=request.user).exists():
            context['role'] = 'buyer'

        elif SellerProfile.objects.filter(user=request.user).exists():
            context['role'] = 'seller'

    return render(request, 'menu/home.html', context)


# SELLER SHOP PAGE (visible to buyers)
def seller_shop(request, seller_id):

    seller = get_object_or_404(SellerProfile, id=seller_id)

    foods = Food.objects.filter(
        seller=seller,
        quantity__gt=0
    ).order_by('-date_added')

    for food in foods:
        food.card_qty_options = range(1, min(5, food.quantity) + 1)

    return render(request, 'menu/seller_shop.html', {
        'seller': seller,
        'foods': foods
    })

"""def buyer_profile(request):
    return render (request, 'menu/buyer_profile.html   ')"""

def meal_plan(request):

    meal_plans = MealPlan.objects.select_related(
        'seller'
    ).filter(
        is_active=True
    ).order_by('-created_at')

    form = BuyerSignupForm()
    active_tab = 'login' if request.GET.get('login') == '1' else 'signup'

    # Where to send the buyer after logging in (e.g. checkout)
    next_url = request.GET.get('next')
    if next_url not in ('checkout', None, ''):
        next_url = None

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
                if next_url:
                    return redirect(next_url)
                return redirect('buyer_dashboard')

            return render(request, 'menu/meal_plan.html', {
                'form': form,
                'active_tab': 'login',
                'login_error': 'Invalid buyer username or password.',
                'meal_plans': meal_plans,
            })

    return render(request, 'menu/meal_plan.html', {
        'form': form,
        'active_tab': active_tab,
        'signup_open': request.method == 'POST' and active_tab == 'signup',
        'meal_plans': meal_plans,
    })


def buyer(request):

    if request.user.is_authenticated:
        if BuyerProfile.objects.filter(user=request.user).exists():
            return redirect('buyer_dashboard')

    form = BuyerSignupForm()
    active_tab = 'login' if request.GET.get('login') == '1' else 'signup'

    # Latest available seller food listings for the public buyer page
    foods = Food.objects.select_related('seller').filter(
        quantity__gt=0
    ).order_by('-date_added')

    # Optional category filter from the category cards, e.g. ?category=Desserts
    category_filter = request.GET.get('category', '')

    valid_categories = [choice[0] for choice in Food.CATEGORY_CHOICES]

    if category_filter not in valid_categories:
        category_filter = ''

    if category_filter:
        foods = foods.filter(category=category_filter)

    foods = foods[:6]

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
                'login_error': 'Invalid buyer username or password.',
                'foods': foods,
                'category_filter': category_filter,
                'categories': Food.CATEGORY_CHOICES,
            })

    return render(request, 'menu/buyer.html', {
        'form': form,
        'active_tab': active_tab,
        'signup_open': request.method == 'POST' and active_tab == 'signup',
        'foods': foods,
        'category_filter': category_filter,
        'categories': Food.CATEGORY_CHOICES,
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

    # Optional category filter from the category cards, e.g. ?category=Main Dishes
    category_filter = request.GET.get('category', '')

    valid_categories = [choice[0] for choice in Food.CATEGORY_CHOICES]

    if category_filter not in valid_categories:
        category_filter = ''

    if category_filter:
        foods = foods.filter(category=category_filter)

    # Cart summary for the quick banner
    cart = request.session.get('cart', {})
    cart_count = 0
    cart_total = Decimal('0.00')
    for food_id, qty in cart.items():
        food = Food.objects.filter(id=food_id).first()
        if food is None:
            continue
        qty = min(int(qty), food.quantity)
        cart_count += qty
        cart_total += food.price * qty

    # Orders still in progress
    active_orders = Order.objects.filter(
        buyer=buyer_profile,
        status__in=['Pending', 'Processing']
    ).order_by('-created_at')[:3]

    # Quantity options for each food card dropdown (1..min(5, stock))
    food_list = []
    for food in foods:
        food.card_qty_options = range(1, min(5, food.quantity) + 1)
        food_list.append(food)

    return render(request, 'menu/buyer_dashboard.html', {
        'buyer_profile': buyer_profile,
        'foods': food_list,
        'cart_count': cart_count,
        'cart_total': cart_total,
        'active_orders': active_orders,
        'category_filter': category_filter,
        'categories': Food.CATEGORY_CHOICES,
    })


from django.http import JsonResponse
from django.views.decorators.http import require_POST
import os
import json as _json
import urllib.request
import urllib.error


GEMINI_MODEL = 'gemini-2.0-flash'

# Models to try, in order - Google renames/retires models over time, so if the
# preferred one 404s we fall back to whatever flash model the key supports.
GEMINI_FALLBACK_MODELS = ['gemini-2.0-flash', 'gemini-2.5-flash', 'gemini-flash-latest', 'gemini-1.5-flash']

CHAT_SYSTEM_PROMPT = (
    "You are the Tapaulicious food allergy assistant for a Malaysian homemade-food ordering app. "
    "You may ONLY discuss the menu data provided below - never invent dishes that are not listed. "
    "When a buyer asks about ingredients or allergens, answer based on the ingredients/description "
    "fields for that dish, and always warn about common allergens (peanuts, tree nuts, eggs, milk, "
    "soy, wheat/gluten, shellfish, fish, sesame). If the menu data does not state an ingredient, say "
    "you are not certain and advise the buyer to message the seller directly. Keep answers short, "
    "friendly and easy to read (max ~120 words). Reply in the same language the buyer uses."
)


def _build_menu_context():
    """Compact list of available foods for the AI prompt."""
    lines = []
    for food in Food.objects.select_related('seller').filter(quantity__gt=0):
        ingredients = food.ingredients or '(ingredients not listed - reason from the description only)'
        lines.append(
            f"- {food.food_name} by {food.seller.shop_name} "
            f"[category: {food.category}] [ingredients: {ingredients}] "
            f"[description: {food.description}]"
        )
    return "\n".join(lines) if lines else "(no food currently available)"


def _call_gemini(api_key, user_message):
    """Call the Gemini generateContent REST API and return the reply text.

    Tries the preferred model first, then falls back through GEMINI_FALLBACK_MODELS
    so the chat keeps working when Google retires a model name.
    """
    payload = {
        "system_instruction": {"parts": [{"text": CHAT_SYSTEM_PROMPT}]},
        "contents": [
            {"role": "user", "parts": [{"text": _build_menu_context()}]},
            {"role": "model", "parts": [{"text": "Understood, I will answer using only this menu."}]},
            {"role": "user", "parts": [{"text": user_message}]},
        ],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 300},
    }
    body = _json.dumps(payload).encode('utf-8')

    last_error = None
    for model in [GEMINI_MODEL] + GEMINI_FALLBACK_MODELS:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        req = urllib.request.Request(
            url,
            data=body,
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = _json.loads(resp.read().decode('utf-8'))
            return data['candidates'][0]['content']['parts'][0]['text']
        except urllib.error.HTTPError as e:
            last_error = e
            if e.code == 404:
                continue  # model name not available for this key - try next
            raise
    raise last_error


@login_required(login_url='buyer')
@require_POST
def buyer_chat(request):
    """AI assistant endpoint for buyer questions about ingredients/allergies."""
    try:
        message = (_json.loads(request.body.decode('utf-8')) or {}).get('message', '').strip()
    except (ValueError, UnicodeDecodeError):
        message = request.POST.get('message', '').strip()

    if not message or len(message) > 500:
        return JsonResponse({'ok': False, 'error': 'Please send a short question.'}, status=400)

    api_key = os.environ.get('GEMINI_API_KEY', '')
    if not api_key:
        return JsonResponse({
            'ok': False,
            'error': 'The AI assistant is not configured yet. Please try again later.'
        }, status=503)

    try:
        reply = _call_gemini(api_key, message)
        return JsonResponse({'ok': True, 'reply': reply})
    except urllib.error.HTTPError as e:
        return JsonResponse({
            'ok': False,
            'error': f'AI service error ({e.code}). Please try again in a moment.'
        }, status=502)
    except Exception:
        return JsonResponse({
            'ok': False,
            'error': 'Could not reach the AI assistant. Please try again.'
        }, status=502)


@login_required(login_url='buyer')
@require_POST
def save_buyer_location(request):
    """Store the buyer's last known GPS location for the Near Me sort."""
    buyer_profile = BuyerProfile.objects.filter(user=request.user).first()

    if buyer_profile is None:
        return JsonResponse({'ok': False}, status=403)

    try:
        lat = float(request.POST.get('latitude'))
        lng = float(request.POST.get('longitude'))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'invalid coordinates'}, status=400)

    buyer_profile.latitude = lat
    buyer_profile.longitude = lng
    buyer_profile.save(update_fields=['latitude', 'longitude'])

    return JsonResponse({'ok': True})


# BUYER PROFILE
@login_required(login_url='buyer')
def buyer_profile(request):
    profile = BuyerProfile.objects.filter(user=request.user).first()

    if profile is None:
        return redirect('buyer')

    if request.method == 'POST':
        form = BuyerProfileForm(
            request.POST,
            request.FILES,
            instance=profile,
            user=request.user
        )

        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('buyer_profile')

        messages.error(request, 'Please check your information and try again.')

    else:
        form = BuyerProfileForm(
            instance=profile,
            user=request.user
        )

    return render(request, 'menu/buyer_profile.html', {
        'buyer_profile': profile,
        'form': form
    })

#DELETE BUYER ACC

@login_required(login_url='buyer')
def delete_buyer_account(request):
    if request.method == 'POST':
        user = request.user

        # Delete the buyer account
        user.delete()

        # Log out the deleted user
        logout(request)

        messages.success(request, 'Your account has been deleted successfully.')
        return redirect('home')

    return redirect('buyer_profile')


@login_required(login_url='buyer')
def my_orders(request):
    buyer_profile = BuyerProfile.objects.filter(user=request.user).first()

    if buyer_profile is None:
        return redirect('buyer')

    orders = Order.objects.filter(
        buyer=buyer_profile
    ).prefetch_related('items').order_by('-created_at')

    return render(request, 'menu/my_orders.html', {
        'buyer_profile': buyer_profile,
        'orders': orders
    })



@login_required(login_url='buyer')
def order_receipt(request, order_id):
    """Downloadable PDF receipt, available only after the seller approves the order."""
    buyer_profile = BuyerProfile.objects.filter(user=request.user).first()

    if buyer_profile is None:
        return redirect('buyer')

    order = get_object_or_404(
        Order.objects.prefetch_related('items__food'),
        id=order_id,
        buyer=buyer_profile
    )

    # Gate: every item must have been accepted (or already completed) by the seller.
    # Rejected items are excluded from the receipt totals.
    items = list(order.items.all())
    rejected = [it for it in items if it.seller_status == 'Rejected']
    receipt_items = [it for it in items if it.seller_status != 'Rejected']
    approved = bool(receipt_items) and all(
        it.seller_status in ('Accepted', 'Processing', 'Completed')
        for it in receipt_items
    )

    if not approved:
        messages.warning(
            request,
            'Your receipt will be available once the seller approves your order.'
        )
        return redirect('order_details', order_id=order.id)

    items_total = sum(it.price * it.quantity for it in receipt_items)

    for it in receipt_items:
        it.line_total = it.price * it.quantity

    template = get_template('menu/receipt.html')
    html = template.render({
        'order': order,
        'items': receipt_items,
        'rejected_items': rejected,
        'items_total': items_total,
        'generated_at': timezone.now(),
    }, request=request)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="tapaulicious-receipt-order-{order.id}.pdf"'
    )
    pisa.CreatePDF(io.BytesIO(html.encode('utf-8')), dest=response)

    return response


@login_required(login_url='buyer')
def order_details(request, order_id):
    buyer_profile = BuyerProfile.objects.filter(user=request.user).first()

    if buyer_profile is None:
        return redirect('buyer')

    order = get_object_or_404(
        Order.objects.prefetch_related('items__food'),
        id=order_id,
        buyer=buyer_profile
    )

    # Map order status to timeline step (0=Placed,1=Preparing,2=On the Way,3=Completed)
    STATUS_STEPS = {
        'Pending': 0,
        'Accepted': 1,
        'Processing': 1,
        'Completed': 3,
        'Cancelled': -1,
        'Rejected': -1,
    }
    order.status_index = STATUS_STEPS.get(order.status, 0)

    # Receipt unlocks only when the seller has accepted every item
    items = list(order.items.all())
    receipt_available = bool(items) and all(
        it.seller_status in ('Accepted', 'Processing', 'Completed')
        for it in items
    )

    return render(request, 'menu/order_details.html', {
        'buyer_profile': buyer_profile,
        'order': order,
        'receipt_available': receipt_available,
    })

@login_required(login_url='buyer')
def buyer_logout(request):
    logout(request)
    return redirect('buyer')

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



@login_required(login_url='buyer')
def checkout(request):

    buyer_profile = BuyerProfile.objects.filter(
        user=request.user
    ).first()

    if buyer_profile is None:
        return redirect('/buyer/?login=1&next=checkout')

    cart = request.session.get('cart', {})
    cart_notes = request.session.get('cart_notes', {})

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

        payment_method = request.POST.get('payment_method', 'COD')
        if payment_method not in ('COD', 'QR'):
            payment_method = 'COD'

        payment_proof = request.FILES.get('payment_proof')

        # QR payment requires proof of payment before the order is submitted
        if payment_method == 'QR' and not payment_proof:
            messages.error(
                request,
                'Please upload your payment receipt for the QR payment, '
                'or choose Cash on Delivery.'
            )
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

                    # Get special instructions for this food
                    note = cart_notes.get(str(food_id), '').strip()

                    order_foods.append({
                        'food': food,
                        'quantity': quantity,
                        'subtotal': subtotal,
                        'note': note
                    })

                # Create the main order
                order = Order.objects.create(
                    buyer=buyer_profile,
                    delivery_address=delivery_address,
                    payment_method=payment_method,
                    payment_proof=payment_proof if payment_method == 'QR' else None,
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
                        seller=food.seller,
                        food_name=food.food_name,
                        seller_name=food.seller.shop_name,
                        price=food.price,
                        quantity=quantity,
                        special_instructions=item['note']
                    )

                    SellerNotification.objects.create(
                        seller=food.seller,
                        notification_type='order',
                        title=f'New order from {buyer_profile.user.username}',
                        message=(
                            f'{buyer_profile.user.username} ordered '
                            f'{quantity} x {food.food_name} '
                            f'(RM{food.price} each).'
                        ),
                        link='/seller/orders/'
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
            request.session['cart_notes'] = {}
            request.session.modified = True

            messages.success(
                request,
                'Order placed successfully! Thank you for your order. '
                'Your homemade food is being prepared with love. ❤️'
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
            'subtotal': subtotal,
            'note': cart_notes.get(str(food_id), '')
        })

    if not checkout_items:
        messages.warning(
            request,
            'Your cart has no available food items.'
        )
        return redirect('view_cart')

    # Only show QR codes for the sellers actually in this cart
    cart_seller_ids = {item['food'].seller_id for item in checkout_items if item['food'].seller_id}
    seller_qrs = [
        {'shop_name': s.shop_name, 'image': s.payment_qr.url}
        for s in SellerProfile.objects.filter(id__in=cart_seller_ids)
        if s.payment_qr
    ]

    return render(request, 'menu/checkout.html', {
        'checkout_items': checkout_items,
        'total_price': total_price,
        'buyer_profile': buyer_profile,
        'seller_qrs': seller_qrs,
    })


@seller_required
def seller_dashboard(request):

    foods = request.seller.foods.order_by('-date_added')
    order_items = request.seller.order_items.all()
    meal_plans = request.seller.meal_plans.order_by('-created_at')

    return render(request, 'menu/seller_dashboard.html', {
        'seller_profile': request.seller,

        'food_count': foods.count(),
        'recent_foods': foods[:4],

        'incoming_orders_count': order_items.filter(
            seller_status='Pending'
        ).count(),

        'completed_orders_count': order_items.filter(
            seller_status='Completed'
        ).count(),

        'recent_meal_plans': meal_plans[:3],
        'meal_plan_count': meal_plans.count(),
    })

@seller_required
@require_POST
def upload_payment_qr(request):
    """Instantly save the seller's payment QR the moment a file is chosen."""
    qr = request.FILES.get('payment_qr')
    if not qr:
        return JsonResponse({'ok': False, 'error': 'no file'}, status=400)
    if not qr.content_type.startswith('image/'):
        return JsonResponse({'ok': False, 'error': 'not an image'}, status=400)

    request.seller.payment_qr = qr
    request.seller.save(update_fields=['payment_qr'])

    return JsonResponse({'ok': True, 'url': request.seller.payment_qr.url})


@seller_required
def verify_payment(request, order_id):
    """Seller confirms the buyer's uploaded QR payment receipt."""
    order = get_object_or_404(Order, id=order_id)

    # Only sellers who have items in this order may verify it
    if not order.items.filter(seller=request.seller).exists():
        messages.error(request, 'This order is not yours to verify.')
        return redirect('seller_orders')

    if request.method == 'POST' and order.payment_method == 'QR' and order.payment_proof:
        order.payment_verified = True
        order.save(update_fields=['payment_verified'])
        messages.success(request, f'Payment for order #{order.id} verified.')

    return redirect('seller_orders')


@seller_required
def seller_orders(request):

    # Only allow the seller to manage their own order items
    if request.method == 'POST':

        item_id = request.POST.get('item_id')
        new_status = request.POST.get('new_status')

        allowed_statuses = [
            'Accepted',
            'Rejected',
            'Processing',
            'Completed',
            'Cancelled'
        ]

        if new_status not in allowed_statuses:
            messages.error(request, 'Invalid order status.')
            return redirect('seller_orders')

        order_item = get_object_or_404(
            OrderItem,
            id=item_id,
            seller=request.seller
        )

        # Check which status changes are allowed
        allowed_transitions = {
            'Pending': ['Accepted', 'Rejected'],
            'Accepted': ['Processing', 'Cancelled'],
            'Processing': ['Completed', 'Cancelled'],
        }

        current_status = order_item.seller_status

        if new_status not in allowed_transitions.get(current_status, []):

            messages.error(
                request,
                'This order status cannot be changed.'
            )

        else:

            order_item.seller_status = new_status
            order_item.save(update_fields=['seller_status'])

            # Keep the parent order's status in sync with its items so the
            # buyer's tracking timeline actually progresses
            order = order_item.order
            item_statuses = list(order.items.values_list('seller_status', flat=True))
            if all(s == 'Completed' for s in item_statuses):
                order.status = 'Completed'
            elif 'Cancelled' in item_statuses and all(
                s in ('Cancelled', 'Rejected') for s in item_statuses
            ):
                order.status = 'Cancelled'
            elif 'Processing' in item_statuses:
                order.status = 'Processing'
            elif 'Accepted' in item_statuses:
                order.status = 'Accepted'
            else:
                order.status = 'Pending'
            order.save(update_fields=['status'])

            messages.success(
                request,
                f'Order #{order_item.order.id} updated to {new_status}.'
            )

        return redirect('seller_orders')

    # Retrieve only this seller's orders
    order_items = request.seller.order_items.select_related(
        'order',
        'order__buyer',
        'order__buyer__user',
        'food'
    ).order_by('-order__created_at')

    # Optional status filter from the summary cards, e.g. ?status=Pending
    status_filter = request.GET.get('status', '')

    if status_filter not in [
        'Pending', 'Accepted', 'Processing', 'Completed'
    ]:
        status_filter = ''

    if status_filter:
        order_items = order_items.filter(seller_status=status_filter)

    # Counts always reflect all of this seller's orders
    all_items = request.seller.order_items

    context = {
        'seller_profile': request.seller,
        'order_items': order_items,
        'status_filter': status_filter,
        'pending_count': all_items.filter(
            seller_status='Pending'
        ).count(),
        'accepted_count': all_items.filter(
            seller_status='Accepted'
        ).count(),
        'processing_count': all_items.filter(
            seller_status='Processing'
        ).count(),
        'completed_count': all_items.filter(
            seller_status='Completed'
        ).count(),
    }

    return render(
        request,
        'menu/seller_orders.html',
        context
    )

@seller_required
def seller_addfood(request):
    seller_profile=SellerProfile.objects.get(user=request.user)
    form = FoodForm(request.POST or None, request.FILES or None)

    if request.method == 'POST':
        if form.is_valid():
            food = form.save(commit=False)
            food.seller = seller_profile
            food.save()

            return redirect('seller_dashboard')

    return render(request, 'menu/seller_addfood.html', {'form': form})

@seller_required
def seller_shop_profile(request):
    form = SellerProfileForm(
        request.POST or None,
        request.FILES or None,
        instance=request.seller
    )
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

#add meal plan
@seller_required
def seller_add_meal_plan(request, pk=None):

    meal_plan = None

    if pk is not None:
        meal_plan = get_object_or_404(
            MealPlan,
            pk=pk,
            seller=request.seller
        )

    if request.method == 'POST':

        plan_name = request.POST.get('plan_name', '').strip()
        description = request.POST.get('description', '').strip()
        duration = request.POST.get('duration', '')
        menu_details = request.POST.get('menu_details', '').strip()
        price_input = request.POST.get('price', '').strip()

        is_active = request.POST.get('is_active') == 'on'

        if not all([
            plan_name,
            description,
            duration,
            menu_details,
            price_input
        ]):
            messages.error(request, 'Please complete all required fields.')

        elif duration not in ['Weekly', 'Monthly']:
            messages.error(request, 'Please select a valid duration.')

        else:
            try:
                price = Decimal(price_input)

                if price <= 0:
                    raise ValueError

                if price > Decimal('999999.99'):
                    raise ValueError

                if meal_plan is None:
                    meal_plan = MealPlan(seller=request.seller)

                meal_plan.plan_name = plan_name
                meal_plan.description = description
                meal_plan.duration = duration
                meal_plan.menu_details = menu_details
                meal_plan.price = price
                meal_plan.is_active = is_active

                meal_plan.save()

                messages.success(
                    request,
                    f'"{meal_plan.plan_name}" saved successfully!'
                )

                return redirect('seller_meal_plans')

            except (InvalidOperation, ValueError):
                messages.error(request, 'Please enter a valid price.')

    return render(request, 'menu/seller_add_meal_plan.html', {
        'seller_profile': request.seller,
        'meal_plan': meal_plan,
    })

#manage meal plan
@seller_required
def seller_meal_plans(request):

    if request.method == 'POST':

        plan_id = request.POST.get('plan_id')

        meal_plan = get_object_or_404(
            MealPlan,
            pk=plan_id,
            seller=request.seller
        )

        meal_plan.delete()

        messages.success(
            request,
            'Meal plan deleted successfully.'
        )

        return redirect('seller_meal_plans')

    meal_plans = request.seller.meal_plans.order_by('-created_at')

    return render(request, 'menu/seller_meal_plans.html', {
        'seller_profile': request.seller,
        'meal_plans': meal_plans,
    })

# BROWSE AVAILABLE MEAL PLANS (BUYER)
@login_required(login_url='buyer')
def buyer_meal_plans(request):

    buyer_profile = BuyerProfile.objects.filter(user=request.user).first()

    if buyer_profile is None:
        return redirect('buyer')

    meal_plans = MealPlan.objects.select_related(
        'seller'
    ).filter(
        is_active=True
    ).order_by('-created_at')

    # Map of plan id -> subscription, so the template knows which
    # plans this buyer is subscribed to or has pending payment for
    my_subscriptions = {
        sub.meal_plan_id: sub
        for sub in MealPlanSubscription.objects.filter(
            buyer=buyer_profile
        ).exclude(status='Cancelled')
    }

    return render(request, 'menu/buyer_meal_plans.html', {
        'buyer_profile': buyer_profile,
        'meal_plans': meal_plans,
        'my_subscriptions': my_subscriptions,
    })


# SUBSCRIBE TO A MEAL PLAN (BUYER)
@login_required(login_url='buyer')
def subscribe_meal_plan(request, plan_id):

    if request.method == 'POST':

        buyer_profile = BuyerProfile.objects.filter(
            user=request.user
        ).first()

        if buyer_profile is None:
            return redirect('buyer')

        meal_plan = get_object_or_404(
            MealPlan,
            pk=plan_id,
            is_active=True
        )

        subscription, created = MealPlanSubscription.objects.get_or_create(
            meal_plan=meal_plan,
            buyer=buyer_profile
        )

        if not created:
            if subscription.status == 'Active':
                messages.info(
                    request,
                    f'You are already subscribed to "{meal_plan.plan_name}".'
                )
                return redirect('buyer_meal_plans')

            subscription.status = 'Pending Payment'
            subscription.save(update_fields=['status'])

        # Notify seller about new subscriber
        if created:
            SellerNotification.objects.create(
                seller=meal_plan.seller,
                notification_type='subscription',
                title=f'New subscriber: {buyer_profile.user.username}',
                message=(
                    f'{buyer_profile.user.username} subscribed to your '
                    f'meal plan "{meal_plan.plan_name}".'
                ),
                link='/seller/meal-plans/subscribers/'
            )

        # Create payment record
        payment = MealPlanPayment.objects.create(
            subscription=subscription,
            amount=meal_plan.price,
            payment_status='Pending',
            payment_method='Demo',
            transaction_reference=f"TP-{uuid.uuid4().hex[:12].upper()}"
        )

        return redirect('meal_plan_payment', payment.id)

    return redirect('buyer_meal_plans')


# DEMO PAYMENT PAGE FOR A MEAL PLAN SUBSCRIPTION (BUYER)
@login_required(login_url='buyer')
def meal_plan_payment(request, payment_id):

    buyer_profile = BuyerProfile.objects.filter(
        user=request.user
    ).first()

    if buyer_profile is None:
        return redirect('buyer')

    payment = get_object_or_404(
        MealPlanPayment,
        pk=payment_id,
        subscription__buyer=buyer_profile
    )

    if request.method == 'POST':

        action = request.POST.get('action')

        if action == 'pay' and payment.payment_status == 'Pending':

            with transaction.atomic():

                payment.payment_status = 'Successful'
                payment.paid_at = timezone.now()
                payment.save(update_fields=[
                    'payment_status',
                    'paid_at'
                ])

                payment.subscription.status = 'Active'
                payment.subscription.save(update_fields=['status'])

            messages.success(
                request,
                f'Payment successful! You are now subscribed to '
                f'"{payment.subscription.meal_plan.plan_name}".'
            )

            return redirect('buyer_meal_plans')

        if action == 'cancel':

            payment.payment_status = 'Failed'
            payment.save(update_fields=['payment_status'])

            payment.subscription.status = 'Cancelled'
            payment.subscription.save(update_fields=['status'])

            messages.warning(
                request,
                'Payment cancelled. You can subscribe again anytime.'
            )

            return redirect('buyer_meal_plans')

    return render(request, 'menu/meal_plan_payment.html', {
        'buyer_profile': buyer_profile,
        'payment': payment,
    })


# SUBSCRIBE TO A MEAL PLAN (BUYER)


# UNSUBSCRIBE FROM A MEAL PLAN (BUYER)
@login_required(login_url='buyer')
def unsubscribe_meal_plan(request, plan_id):

    if request.method == 'POST':

        buyer_profile = BuyerProfile.objects.filter(user=request.user).first()

        if buyer_profile is None:
            return redirect('buyer')

        subscription = MealPlanSubscription.objects.filter(
            meal_plan_id=plan_id,
            buyer=buyer_profile,
            status='Active'
        ).first()

        if subscription:
            subscription.status = 'Cancelled'
            subscription.save(update_fields=['status'])
            messages.success(request, 'Subscription cancelled.')
        else:
            messages.warning(request, 'You are not subscribed to this plan.')

    return redirect('buyer_meal_plans')


# SELLER NOTIFICATIONS PAGE
@seller_required
def seller_notifications(request):

    notifications = request.seller.notifications.all()[:50]

    # Opening the page marks everything as read, so the red badge clears
    request.seller.notifications.filter(is_read=False).update(is_read=True)

    return render(request, 'menu/seller_notifications.html', {
        'seller_profile': request.seller,
        'notifications': notifications,
    })


# SELLER: VIEW MEAL PLAN SUBSCRIBERS
@seller_required
def seller_meal_plan_subscribers(request):

    meal_plans = request.seller.meal_plans.prefetch_related(
        'subscriptions__buyer__user'
    ).order_by('-created_at')

    total_subscribers = MealPlanSubscription.objects.filter(
        meal_plan__seller=request.seller,
        status='Active'
    ).count()

    pending_payments = MealPlanSubscription.objects.filter(
        meal_plan__seller=request.seller,
        status='Pending Payment'
    ).count()

    return render(request, 'menu/seller_meal_plan_subscribers.html', {
        'seller_profile': request.seller,
        'meal_plans': meal_plans,
        'total_subscribers': total_subscribers,
        'pending_payments': pending_payments,
    })
