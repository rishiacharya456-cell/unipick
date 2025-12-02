# shop/tasks.py
import requests
from django.conf import settings
from celery import shared_task
from shop.models import Product, Wishlist, CartItem


FCM_SERVER_KEY = settings.FCM_SERVER_KEY
FCM_URL = "https://fcm.googleapis.com/fcm/send"


def send_fcm_topic(topic, title, body):
    """Send notification to FCM topic"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"key={FCM_SERVER_KEY}",
    }

    payload = {
        "to": f"/topics/{topic}",
        "notification": {
            "title": title,
            "body": body,
        },
        "data": {
            "click_action": "FLUTTER_NOTIFICATION_CLICK",
        }
    }

    response = requests.post(FCM_URL, json=payload, headers=headers)
    print("FCM RESPONSE:", response.text)
    return response.text


# ---------------------------------------------------------
# 1) WISHLIST PRICE DROP CHECK
# ---------------------------------------------------------
@shared_task
def check_wishlist_price_drop():
    """Check wishlist products for price drop"""
    items = WishlistItem.objects.select_related('product', 'user')

    for item in items:
        product = item.product

        if item.last_known_price > product.price:
            drop_amount = item.last_known_price - product.price

            send_fcm_topic(
                topic="wishlist_updates",
                title="💥 Price Drop Alert!",
                body=f"{product.name} dropped by ₹{drop_amount}."
            )

        # update the stored price
        item.last_known_price = product.price
        item.save()


# ---------------------------------------------------------
# 2) CART PRICE DROP CHECK
# ---------------------------------------------------------
@shared_task
def check_cart_price_drop():
    """Check cart items for price drop"""
    items = CartItem.objects.select_related('product', 'user')

    for item in items:
        product = item.product

        if item.last_known_price > product.price:
            drop_amount = item.last_known_price - product.price

            send_fcm_topic(
                topic="cart_updates",
                title="🛒 Cart Price Drop!",
                body=f"The price of {product.name} decreased by ₹{drop_amount}."
            )

        item.last_known_price = product.price
        item.save()


# ---------------------------------------------------------
# 3) SEND TEST NOTIFICATION (WISHLIST + CART)
# ---------------------------------------------------------
@shared_task
def send_test_alerts():
    send_fcm_topic(
        topic="wishlist_updates",
        title="Test Wishlist Notification",
        body="This is a test from Celery."
    )

    send_fcm_topic(
        topic="cart_updates",
        title="Test Cart Notification",
        body="This is a test from Celery."
    )
