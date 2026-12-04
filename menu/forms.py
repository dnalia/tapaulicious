
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import BuyerProfile, SellerProfile


class BuyerSignupForm(UserCreationForm):

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=15)

    delivery_address = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Enter your delivery address'
        })
    )

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'username', 'email',
            'phone_number', 'delivery_address',
            'password1', 'password2'
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']

        if commit:
            user.save()
            BuyerProfile.objects.create(
                user=user,
                phone_number=self.cleaned_data['phone_number'],
                delivery_address=self.cleaned_data['delivery_address']
            )

        return user


class SellerSignupForm(UserCreationForm):

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=15)
    shop_name = forms.CharField(max_length=100)
    food_category = forms.CharField(max_length=100)
    business_description = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3})
    )
    pickup_address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3})
    )

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'username', 'email',
            'phone_number', 'shop_name', 'food_category',
            'business_description', 'pickup_address',
            'password1', 'password2'
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']

        if commit:
            user.save()
            SellerProfile.objects.create(
                user=user,
                phone_number=self.cleaned_data['phone_number'],
                shop_name=self.cleaned_data['shop_name'],
                food_category=self.cleaned_data['food_category'],
                business_description=self.cleaned_data['business_description'],
                pickup_address=self.cleaned_data['pickup_address']
            )

        return user
