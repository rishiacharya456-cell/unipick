from django.core.management.base import BaseCommand
from shop.fcm import send_to_topic
from shop.models import CartItem, Cart

class Command(BaseCommand):
    help = "Send cart notifications depending on cart state"

    def handle(self, *args, **options):

        # ----------------------------------------
        # CASE 1 → If ALL carts are EMPTY
        # ----------------------------------------
        has_any_items = CartItem.objects.exists()

        if not has_any_items:
            send_to_topic(
                "all_users",
                "Your cart is empty",
                "Explore UniPick and add your first item ❤️"
            )
            self.stdout.write("Sent EMPTY CART reminder")
            return  # stop here

        # -------------------------------------------------
        # CASE 2 → There ARE items in carts but no orders
        # -------------------------------------------------
        send_to_topic(
            "all_users",
            "Your cart is waiting for you",
            "Don't miss out! Your saved items are still in your cart 🛒"
        )
        self.stdout.write("Sent CART REMAINDER")
