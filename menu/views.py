from django.shortcuts import render, redirect
from .forms import BuyerSignupForm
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
    return render(request, 'menu/seller_login.html')