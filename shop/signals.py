from django.db.models.signals import post_save
from django.dispatch import receiver
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.utils import timezone

from .models import Order, RiderNotification, AdminNotification
from .fcm import send_to_topic
from shop.utils import broadcast_admin_stats


@receiver(post_save, sender=Order)
def unified_order_signal(sender, instance, created, **kwargs):
    """
    ONE signal handling everything:
    - Admin dashboard stats live update
    - Admin notifications
    - Rider notifications (WebSocket)
    - FCM push notifications
    """

    # ---------------------------------------------------------
    # 1) REAL-TIME ADMIN DASHBOARD STATS UPDATE (WEBSOCKET)
    # ---------------------------------------------------------
    try:
        broadcast_admin_stats()
    except Exception as e:
        print("⚠️ Error broadcasting admin stats:", e)

    # ---------------------------------------------------------
    # 2) ADMIN NOTIFICATION
    # ---------------------------------------------------------
    if created:
        try:
            AdminNotification.objects.create(
                title="New Order Received",
                message=f"Order #{instance.id} placed by {instance.user.username}"
            )
        except Exception as e:
            print("⚠️ Error creating admin notification:", e)

    # ---------------------------------------------------------
    # 3) FCM PUSH NOTIFICATIONS
    # ---------------------------------------------------------
    try:
        if created:
            send_to_topic(
                "all_users",
                "Order Placed",
                f"Your order #{instance.id} has been successfully placed.",
                data={"type": "order_placed", "order_id": str(instance.id)},
            )
        else:
            status = instance.status

            fcm_messages = {
                "Assigned": ("Order Assigned", f"Order #{instance.id} assigned to rider."),
                "Picked": ("Out for Delivery", f"Order #{instance.id} is out for delivery."),
                "Delivered": ("Order Delivered", f"Order #{instance.id} delivered successfully."),
                "Cancelled": ("Order Cancelled", f"Order #{instance.id} was cancelled."),
            }

            if status in fcm_messages:
                title, body = fcm_messages[status]
                send_to_topic("all_users", title, body)

    except Exception as e:
        print("⚠️ Error sending FCM:", e)

    # ---------------------------------------------------------
    # 4) RIDER NOTIFICATION + WEBSOCKET LIVE SEND
    # ---------------------------------------------------------
    try:
        rider = instance.assigned_rider
        if rider:
            msg = None

            if created:
                msg = f"New Order #{instance.id} assigned to you."
            elif instance.status.lower() == "picked":
                msg = f"You picked Order #{instance.id}."
            elif instance.status.lower() == "delivered":
                msg = f"Order #{instance.id} delivered."
            elif instance.status.lower() == "cancelled":
                msg = f"Order #{instance.id} was cancelled."

            if msg:
                # save to DB
                notif = RiderNotification.objects.create(
                    rider=rider,
                    message=msg,
                    created_at=timezone.now()
                )

                # send live websocket
                channel_layer = get_channel_layer()
                async_to_sync(channel_layer.group_send)(
                    f"rider_{rider.id}",
                    {
                        "type": "rider_notification",
                        "message": msg,
                        "time": notif.created_at.strftime("%H:%M"),
                        "order_id": instance.id,
                    }
                )

    except Exception as e:
        print("⚠️ Error sending rider notification:", e)




from django.db.models.signals import post_save
from django.dispatch import receiver
from shop.models import Order, Review, RewardTransaction, UserProfile

# ============================
# 1️⃣ ORDER STATUS REWARD LOGIC
# ============================

@receiver(post_save, sender=Order)
def reward_for_order_status(sender, instance, created, **kwargs):
    if created:
        return  # Only check on updates

    user = instance.user
    profile = UserProfile.objects.get(user=user)

    # Delivered → +100 points
    if instance.status == "Delivered" and instance.is_reviewed is False:
        profile.reward_points += 100
        profile.save()

        RewardTransaction.objects.create(
            user=user,
            points=100,
            transaction_type="EARNED",
            description=f"Order #{instance.id} delivered"
        )

    # Cancelled → -50 points
    if instance.status == "Cancelled":
        profile.reward_points -= 50
        profile.reward_points = max(0, profile.reward_points)
        profile.save()

        RewardTransaction.objects.create(
            user=user,
            points=-50,
            transaction_type="DEDUCTED",
            description=f"Order #{instance.id} cancelled"
        )

    # Return requested → -100 points
    if instance.is_return_requested:
        profile.reward_points -= 100
        profile.reward_points = max(0, profile.reward_points)
        profile.save()

        RewardTransaction.objects.create(
            user=user,
            points=-100,
            transaction_type="DEDUCTED",
            description=f"Order #{instance.id} return requested"
        )

    # Replace requested → -30 points
    if instance.cancelled_by_rider:
        profile.reward_points -= 30
        profile.reward_points = max(0, profile.reward_points)
        profile.save()

        RewardTransaction.objects.create(
            user=user,
            points=-30,
            transaction_type="DEDUCTED",
            description=f"Order #{instance.id} replaced"
        )


# ============================
# 2️⃣ REVIEW REWARD LOGIC
# ============================

@receiver(post_save, sender=Review)
def reward_for_review(sender, instance, created, **kwargs):
    if not created:
        return

    user = instance.user
    profile = UserProfile.objects.get(user=user)

    # Add review points only once per order
    if instance.order_item and instance.order_item.order.is_reviewed is False:

        profile.reward_points += 100
        profile.save()

        RewardTransaction.objects.create(
            user=user,
            points=100,
            transaction_type="REVIEW",
            description=f"Review posted for {instance.product.name}"
        )

        # Mark order reviewed
        order = instance.order_item.order
        order.is_reviewed = True
        order.save()
