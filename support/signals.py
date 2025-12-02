from django.db.models.signals import post_save
from django.dispatch import receiver
from shop.models import Refund
from .models import UniMessage


@receiver(post_save, sender=Refund)
def sync_refund_status(sender, instance, created, **kwargs):
    """
    Sync Refund updates to UniMessage objects related to this order.
    We assume messages include order_id reference.
    """
    try:
        UniMessage.objects.filter(
            conversation__user=instance.order.user  # filter by same user
        ).update(
            message=f"Refund Updated: {instance.status} | Amount: {instance.refund_amount}",
        )

    except Exception as e:
        print("⚠️ Signal error:", e)
