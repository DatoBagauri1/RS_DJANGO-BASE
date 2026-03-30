import json
from pathlib import Path
from django.db.models import Sum
from .models import Category, Product, Cart, CartItem


def get_menu_file_path():
    return Path(__file__).resolve().parent / 'data' / 'menu.json'


def load_menu_json():
    menu_file = get_menu_file_path()
    with open(menu_file, encoding='utf-8') as handle:
        return json.load(handle)


def sync_menu_from_json():
    menu_data = load_menu_json()
    valid_menu = {}

    for section in menu_data:
        category_name = section.get('category', '').strip()
        items = [item for item in section.get('items', []) if item.get('name', '').strip()]
        if not category_name or not items:
            continue

        category, _ = Category.objects.get_or_create(name=category_name)
        valid_menu[category_name] = set()

        for item_data in items:
            product_name = item_data.get('name', '').strip()
            if not product_name:
                continue
            valid_menu[category_name].add(product_name)
            product, created = Product.objects.get_or_create(
                category=category,
                name=product_name,
                defaults={
                    'price': item_data.get('price', 0),
                    'description': item_data.get('description', '').strip(),
                    'image': item_data.get('image', '').strip(),
                }
            )
            if not created:
                updated = False
                if product.price != item_data.get('price', 0):
                    product.price = item_data.get('price', 0)
                    updated = True
                if product.description != item_data.get('description', '').strip():
                    product.description = item_data.get('description', '').strip()
                    updated = True
                if product.image != item_data.get('image', '').strip():
                    product.image = item_data.get('image', '').strip()
                    updated = True
                if updated:
                    product.save()

        for product in category.products.exclude(name__in=valid_menu[category_name]):
            if not product.orderitem_set.exists():
                product.delete()

    for category in Category.objects.exclude(name__in=valid_menu.keys()):
        for product in category.products.all():
            if not product.orderitem_set.exists():
                product.delete()
        if not category.products.exists():
            category.delete()

    return valid_menu


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    session_cart_id = request.session.get('cart_id')
    if session_cart_id:
        cart = Cart.objects.filter(id=session_cart_id, user__isnull=True).first()
        if cart:
            return cart

    cart = Cart.objects.create()
    request.session['cart_id'] = cart.id
    return cart


def merge_session_cart(request, user):
    session_cart_id = request.session.get('cart_id')
    if not session_cart_id:
        return

    try:
        session_cart = Cart.objects.get(id=session_cart_id, user__isnull=True)
    except Cart.DoesNotExist:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    for item in session_cart.items.all():
        cart_item, created = CartItem.objects.get_or_create(
            cart=user_cart,
            product=item.product,
            defaults={'quantity': item.quantity}
        )
        if not created:
            cart_item.quantity += item.quantity
            cart_item.save()

    session_cart.delete()
    request.session.pop('cart_id', None)


def get_cart_item_count(request):
    cart = get_or_create_cart(request)
    return cart.items.aggregate(total=Sum('quantity'))['total'] or 0
