from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import BuyerSignupForm, SellerSignupForm
from .models import BuyerProfile
from .models import SellerProfile, Food, BuyerProfile


# Create your views here.
def home(request):
    return render(request, 'menu/home.html')

def buyer_profile(request):
    return render (request, 'menu/buyer_profile.html   ')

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


@login_required
def seller_dashboard(request):
    return render(request, 'menu/seller_dashboard.html')

@login_required
def seller_addfood(request):

    seller_profile = SellerProfile.objects.filter(
        user=request.user
    ).first()

    if seller_profile is None:
        return redirect('seller_login')

    if request.method == 'POST':
        food_name = request.POST.get('food_name')
        description = request.POST.get('description')
        category = request.POST.get('category')
        price = request.POST.get('price')
        quantity = request.POST.get('quantity')
        image = request.FILES.get('image')

        Food.objects.create(
            seller=seller_profile,
            food_name=food_name,
            description=description,
            category=category,
            price=price,
            quantity=quantity,
            image=image
        )

        return redirect('seller_dashboard')

    return render(request, 'menu/seller_addfood.html')