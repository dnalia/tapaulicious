
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import BuyerProfile, SellerProfile, Food


class BuyerSignupForm(UserCreationForm):

    first_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Enter your first name'})
    )
    last_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Enter your last name'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'Enter your email address'})
    )
    phone_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 012-345 6789'})
    )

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

class FoodForm(forms.ModelForm):
    class Meta:
        model = Food
        fields = ['food_name', 'description', 'ingredients', 'category', 'price', 'quantity', 'image']
        widgets = {
            'food_name': forms.TextInput(attrs={'placeholder': 'e.g. Nasi Lemak Ayam Berempah'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Tell buyers what makes your food special...'}),
            'ingredients': forms.Textarea(attrs={'rows': 2, 'placeholder': 'e.g. rice, sambal, egg, anchovies, peanuts (helps buyers with allergies)'}),
            'price': forms.NumberInput(attrs={'placeholder': '0.00', 'step': '0.01', 'min': '0'}),
            'quantity': forms.NumberInput(attrs={'min': '0'}),
        }
        labels = {
            'ingredients': 'Ingredients (for the AI allergy assistant)',
        }

class SellerProfileForm(forms.ModelForm):
    class Meta:
        model = SellerProfile
        fields = ['shop_name', 'phone_number', 'food_category', 'payment_qr',
                  'business_description', 'pickup_address', 'latitude', 'longitude']
        widgets = {
            'shop_name': forms.TextInput(attrs={'placeholder': 'e.g. Dapur Mak Mah'}),
            'phone_number': forms.TextInput(attrs={'placeholder': 'e.g. 012-3456789'}),
            'food_category': forms.TextInput(attrs={'placeholder': 'e.g. Kuih, rice meals, baked goods'}),
            'business_description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Tell buyers about your homemade food...'}),
            'pickup_address': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Where buyers can collect their orders'}),
            # Coordinates are filled by the "Use My Current Location" GPS button
            'latitude': forms.HiddenInput(),
            'longitude': forms.HiddenInput(),
            'payment_qr': forms.FileInput(attrs={'accept': 'image/*'}),
        }


class BuyerProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = BuyerProfile
        fields = ['phone_number', 'delivery_address', 'profile_picture']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields['first_name'].initial = self.user.first_name
            self.fields['last_name'].initial = self.user.last_name
            self.fields['username'].initial = self.user.username
            self.fields['email'].initial = self.user.email

    def clean_username(self):
        username = self.cleaned_data['username']

        if User.objects.exclude(pk=self.user.pk).filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')

        return username

    def clean_email(self):
        email = self.cleaned_data['email']

        if User.objects.exclude(pk=self.user.pk).filter(email=email).exists():
            raise forms.ValidationError('This email is already registered.')

        return email

    def save(self, commit=True):
        profile = super().save(commit=False)

        self.user.first_name = self.cleaned_data['first_name']
        self.user.last_name = self.cleaned_data['last_name']
        self.user.username = self.cleaned_data['username']
        self.user.email = self.cleaned_data['email']

        if commit:
            self.user.save()
            profile.save()

        return profile