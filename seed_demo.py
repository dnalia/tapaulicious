"""One-command seed script: recreates demo sellers, buyer, foods (with images from local media folder), meal plan.

Usage on PythonAnywhere/Render console:
    python manage.py shell < seed_demo.py
"""
from django.contrib.auth.models import User
from menu.models import BuyerProfile, SellerProfile, Food, MealPlan
from django.core.files.base import ContentFile
import os

# --- SELLERS ---
su1, c1 = User.objects.get_or_create(username='auntyrosie', defaults={
    'first_name': 'Rosie', 'email': 'rosie@tapaulicious.com'})
su1.set_password('seller123'); su1.save()
s1, _ = SellerProfile.objects.get_or_create(user=su1, defaults={
    'phone_number': '0123456789',
    'shop_name': "Rosie's Kitchen",
    'food_category': 'Main Dishes',
    'business_description': 'Authentic Malay home cooking, just like grandma made. Fresh ingredients daily!',
    'pickup_address': 'No. 12, Jalan Merdeka, Skudai, Johor'})
s1.latitude, s1.longitude = 1.5586, 103.6298   # near UTM KTDI

su2, c2 = User.objects.get_or_create(username='unclelim', defaults={
    'first_name': 'Lim', 'email': 'lim@tapaulicious.com'})
su2.set_password('seller123'); su2.save()
s2, _ = SellerProfile.objects.get_or_create(user=su2, defaults={
    'phone_number': '01198765432',
    'shop_name': "Uncle Lim's Delights",
    'food_category': 'Snacks',
    'business_description': 'Homemade Chinese pastries, kuih and snacks. Baked fresh every morning.',
    'pickup_address': 'No. 8, Taman Universiti, Skudai, Johor'})
s2.latitude, s2.longitude = 1.5345, 103.6522   # Taman Universiti
print('sellers ok')

# --- BUYER ---
bu, c3 = User.objects.get_or_create(username='dinabuyer', defaults={
    'first_name': 'Dina Alia', 'email': 'dina@student.utm.my'})
bu.set_password('buyer123'); bu.save()
BuyerProfile.objects.get_or_create(user=bu, defaults={
    'phone_number': '0139998887',
    'delivery_address': 'Kolej Tun Dr Ismail, Universiti Teknologi Malaysia, 81310 Skudai, Johor'})
print('buyer ok')

# --- FOODS ---
foods = [
    (s1, 'Nasi Lemak Bungkus', 'Fragrant coconut rice with sambal, fried egg, anchovies and peanuts. Wrapped in banana leaf.', 'Main Dishes', '5.50', 20,
     'rice, coconut milk, sambal (chili), fried egg, anchovies (ikan bilis), peanuts, cucumber',
     'food_images/nasi_lemak_bungkus.jpg'),
    (s1, 'Ayam Penyet', 'Smashed fried chicken with sambal belacan, tempeh, tauhu and rice.', 'Main Dishes', '8.00', 15,
     'chicken, flour (wheat/gluten), rice, sambal belacan (shrimp paste), tempeh (soy), tauhu (soy), cucumber',
     'food_images/ayam_penyet.jpg'),
    (s1, 'Mee Goreng Mamak', 'Stir-fried yellow noodles with egg, tauhu, prawns and a sweet-spicy mamak sauce.', 'Main Dishes', '6.50', 18,
     'wheat noodles (gluten), egg, tofu (soy), prawns (shellfish), garlic, sweet soy sauce (soy)',
     'food_images/mee_goreng_mamak.jpg'),
    (s1, 'Teh Ais', 'Iced milk tea, hand-pulled frothy and sweet.', 'Drinks', '2.50', 40,
     'black tea, condensed milk (dairy), sugar, ice',
     'food_images/teh_ais.jpg'),
    (s2, 'Kuih Lapis', 'Steamed layered pandan coconut cake, soft and springy.', 'Snacks', '3.00', 30,
     'rice flour, pandan, coconut milk (no nuts, no egg)',
     'food_images/kuih_lapis.jpg'),
    (s2, 'Chicken Curry Puff', 'Flaky pastry filled with curried chicken and potato.', 'Snacks', '2.80', 35,
     'wheat flour pastry (gluten), chicken, potato, curry powder',
     'food_images/chicken_curry_puff.jpg'),
    (s2, 'Ondeh-Ondeh', 'Glutinous rice balls with molten gula melaka and grated coconut.', 'Desserts', '4.00', 25,
     'glutinous rice flour, gula melaka (palm sugar), grated coconut (no nuts, no egg)',
     'food_images/on_deh_on_deh.jpg'),
    (s2, 'Banana Cake', 'Moist steamed banana cake, not too sweet.', 'Baked Goods', '6.00', 12,
     'banana, wheat flour (gluten), egg, butter (dairy), sugar',
     'food_images/banana_cake.jpg'),
]
import glob
for seller, name, desc, cat, price, qty, ingredients, img_path in foods:
    if Food.objects.filter(seller=seller, food_name=name).exists():
        continue
    f = Food(seller=seller, food_name=name, description=desc, category=cat,
             price=price, quantity=qty, ingredients=ingredients)
    # attach image from the committed media folder if present
    matches = glob.glob('media/' + img_path) or glob.glob('media/food_images/' + os.path.basename(img_path))
    if matches:
        with open(matches[0], 'rb') as fh:
            f.image.save(os.path.basename(img_path), ContentFile(fh.read()))
    f.save()
    print('food:', name)

# --- MEAL PLAN ---
if not MealPlan.objects.filter(seller=s1).exists():
    MealPlan.objects.create(
        seller=s1,
        plan_name='Weekly Lunch Plan',
        description='5 homemade lunches delivered every weekday. Menu changes weekly!',
        duration='Weekly',
        menu_details='Mon: Nasi Lemak | Tue: Ayam Penyet | Wed: Mee Goreng | Thu: Chicken Rice | Fri: Fried Rice',
        price='22.50')
    print('meal plan ok')

print('SEED COMPLETE')
