from .models import Cart, CartItem

def cart_item_count(request):
    """Make cart count available globally (in all templates)"""
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
        if cart:
            return {"cart_count": CartItem.objects.filter(cart=cart).count()}
    return {"cart_count": 0}

from .models import SearchTerm

def popular_searches(request):
    return {
        "popular_searches": SearchTerm.objects.order_by("-count")[:10]
    }

from shop.models import Product, Order
from django.contrib.auth import get_user_model

def admin_stats(request):
    User = get_user_model()
    return {
        "total_products": Product.objects.count(),
        "total_orders": Order.objects.count(),
        "total_users": User.objects.count(),
    }
