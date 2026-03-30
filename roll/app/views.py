from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.models import User
from django.db.models import Prefetch
from django.urls import reverse

from .models import CartItem, Category, Order, OrderItem, Product
from .utils import get_cart_item_count, get_or_create_cart, merge_session_cart, sync_menu_from_json


def home(request):
    valid_menu = sync_menu_from_json()
    valid_product_names = [name for names in valid_menu.values() for name in names]

    categories = Category.objects.filter(name__in=valid_menu.keys()).order_by('name').prefetch_related(
        Prefetch(
            'products',
            queryset=Product.objects.filter(name__in=valid_product_names),
        )
    )

    return render(request, 'menu.html', {
        'categories': categories,
        'cart_item_count': get_cart_item_count(request),
    })


def add_to_cart(request, product_id):
    if request.method != 'POST':
        return redirect('home')

    product = get_object_or_404(Product, pk=product_id)
    cart = get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1},
    )
    if not created:
        cart_item.quantity += 1
        cart_item.save()

    return redirect(request.META.get('HTTP_REFERER', reverse('home')))


def cart_view(request):
    cart = get_or_create_cart(request)

    if request.method == 'POST':
        action = request.POST.get('action')
        item_id = request.POST.get('item_id')
        if item_id:
            cart_item = get_object_or_404(CartItem, pk=item_id, cart=cart)
            if action == 'update':
                quantity = int(request.POST.get('quantity', 1))
                cart_item.quantity = quantity if quantity > 0 else 1
                cart_item.save()
            elif action == 'remove':
                cart_item.delete()
        return redirect('cart')

    items = cart.items.select_related('product')
    total = sum(item.total_price for item in items)

    return render(request, 'cart.html', {
        'cart_items': items,
        'cart_total': total,
        'cart_item_count': get_cart_item_count(request),
    })


def product_detail(request, product_id):
    product = get_object_or_404(Product, pk=product_id)

    return render(request, 'product_detail.html', {
        'product': product,
        'cart_item_count': get_cart_item_count(request),
    })


def checkout(request):
    cart = get_or_create_cart(request)
    items = cart.items.select_related('product')
    total = sum(item.total_price for item in items)
    error_message = ''
    form_data = {
        'full_name': '',
        'phone': '',
        'address': '',
        'note': '',
    }

    if request.method == 'POST':
        form_data['full_name'] = request.POST.get('full_name', '').strip()
        form_data['phone'] = request.POST.get('phone', '').strip()
        form_data['address'] = request.POST.get('address', '').strip()
        form_data['note'] = request.POST.get('note', '').strip()

        if not form_data['full_name'] or not form_data['phone'] or not form_data['address']:
            error_message = 'Please complete all required fields.'
        elif not items:
            error_message = 'Your cart is empty. Add items before checkout.'
        else:
            order = Order.objects.create(
                full_name=form_data['full_name'],
                phone=form_data['phone'],
                address=form_data['address'],
                note=form_data['note'],
                total_price=total,
            )
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                )
            cart.items.all().delete()
            if not request.user.is_authenticated:
                request.session.pop('cart_id', None)
            return redirect('order_success')

    return render(request, 'checkout.html', {
        'cart_items': items,
        'cart_total': total,
        'form': form_data,
        'error_message': error_message,
        'cart_item_count': get_cart_item_count(request),
    })


def order_success(request):
    return render(request, 'success.html', {
        'cart_item_count': get_cart_item_count(request),
    })


def login_view(request):
    error_message = ''
    form_data = {'username': ''}
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        form_data['username'] = username
        user = authenticate(request, username=username, password=password)
        if user:
            merge_session_cart(request, user)
            auth_login(request, user)
            return redirect('home')
        error_message = 'Invalid username or password.'

    return render(request, 'login.html', {
        'error_message': error_message,
        'form': form_data,
        'cart_item_count': get_cart_item_count(request),
    })


def register_view(request):
    error_message = ''
    form_data = {'username': '', 'email': ''}
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        password_confirm = request.POST.get('password_confirm', '').strip()

        form_data['username'] = username
        form_data['email'] = email

        if not username or not email or not password or not password_confirm:
            error_message = 'All fields are required.'
        elif password != password_confirm:
            error_message = 'Passwords do not match.'
        elif User.objects.filter(username=username).exists():
            error_message = 'Username is already taken.'
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            merge_session_cart(request, user)
            auth_login(request, user)
            return redirect('home')

    return render(request, 'register.html', {
        'error_message': error_message,
        'form': form_data,
        'cart_item_count': get_cart_item_count(request),
    })


def logout_view(request):
    auth_logout(request)
    return redirect('home')
