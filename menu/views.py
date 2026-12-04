from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import BuyerSignupForm, SellerSignupForm
from .models import SellerProfile, Food

# Create your views here.
def home(request):
    return render(request, 'menu/home.html')

def buyer(request):
    if request.method == 'POST':
        form = BuyerSignupForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('buyer')
    else:
        form = BuyerSignupForm()

    return render(request, 'menu/buyer.html', {
        'form': form,
        'signup_open': request.method == 'POST'
    })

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