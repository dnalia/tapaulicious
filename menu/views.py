from django.shortcuts import render

# Create your views here.
def home(request):
    return render(request, 'menu/home.html')

def buyer(request):
    return render(request, 'menu/buyer.html')

def seller(request):
    return render(request, 'menu/seller.html')