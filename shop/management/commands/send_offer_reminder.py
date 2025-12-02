# shop/management/commands/send_offer_reminder.py
from django.core.management.base import BaseCommand
from shop.fcm import send_to_topic
from django.conf import settings

class Command(BaseCommand):
    help = "Send an offer reminder to all users"

    def handle(self, *args, **options):
        topic = settings.FCM_DEFAULT_TOPIC
        title = "Limited time offer — 20% off!"
        body = "Hurry — the offer ends soon. Tap to shop now."
        try:
            res = send_to_topic(topic, title, body, data={"url": "/offers"})
            self.stdout.write(self.style.SUCCESS(f"Sent: {res}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(str(e)))
