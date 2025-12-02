# shop/fcm.py
import os
import json
import logging
from typing import Optional, Dict

import firebase_admin
from firebase_admin import credentials, messaging

logger = logging.getLogger(__name__)

SERVICE_ACCOUNT_PATH = os.environ.get(
    "FCM_SERVICE_ACCOUNT_FILE",
       r"C:\Users\rishi\OneDrive\Desktop\pickuni_backend\pickuni_backend\key\unipick.json"
)

if not os.path.exists(SERVICE_ACCOUNT_PATH):
    raise FileNotFoundError(f"FCM service account JSON not found at {SERVICE_ACCOUNT_PATH}")

cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)

def send_to_topic(topic: str, title: str, body: str, data: Optional[Dict]=None, android_priority: str = "high"):
    """
    Send a notification to a topic (e.g. 'all_users').
    Returns the message id on success.
    """
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        data=data or {},
        topic=topic,
        android=messaging.AndroidConfig(priority=android_priority),
        apns=messaging.APNSConfig(headers={"apns-priority": "10"})
    )
    result = messaging.send(message)
    logger.info("send_to_topic result=%s", result)
    return result

def send_to_token(token: str, title: str, body: str, data: Optional[Dict]=None):
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        token=token,
        data=data or {},
        android=messaging.AndroidConfig(priority="high"),
        apns=messaging.APNSConfig(headers={"apns-priority": "10"})
    )
    return messaging.send(message)

def subscribe_tokens_to_topic(tokens: list, topic: str):
    if not tokens:
        return None
    response = messaging.subscribe_to_topic(tokens, topic)
    logger.info("Subscribed %s tokens to %s (success=%s, failure=%s)",
                len(tokens), topic, response.success_count, response.failure_count)
    return response

def unsubscribe_tokens_from_topic(tokens: list, topic: str):
    if not tokens:
        return None
    return messaging.unsubscribe_from_topic(tokens, topic)
