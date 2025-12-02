# support/chatbot.py
"""
Unified support/chatbot helpers for ASGI consumers (Django Channels).

- Option A style: primary flow logic lives here (track/cancel/return/replace).
- Designed to be attached to an AsyncWebsocketConsumer via attach_to_consumer(self).
- Defensive and synchronous DB access wrapped with sync_to_async for Channels.
"""

import json
import re
import logging
import asyncio
import uuid
from typing import Any, Dict, Optional, List, Tuple

from asgiref.sync import sync_to_async
from django.utils import timezone
from django.utils.crypto import get_random_string

# Models & external handlers (adjust imports to your project)
from .models import UniConversation, UniMessage, ReturnRequest
from shop.models import Order, OrderItem, Refund
from .replace_handler import ReplaceFlowHandler
from .return_handler import ReturnService

logger = logging.getLogger("support.chatbot")

# ----------------------------
# Configuration
# ----------------------------
AGENT_AUTO_TIMEOUT = 20  # seconds before agent-request auto-cancels
# In-memory queue. For multi-process deployments replace with Redis/DB.
PENDING_AGENT_REQUESTS: Dict[str, Dict[str, Any]] = {}
PENDING_LOCK = asyncio.Lock()


def time_now_iso() -> str:
    return timezone.now().isoformat()


def _make_message_id() -> str:
    """Unique id for each outgoing message to help clients dedupe."""
    return uuid.uuid4().hex


# =========================================================
# -------------------- DB HELPERS -------------------------
# =========================================================

@sync_to_async
def _get_or_create_conversation_sync(session: Dict[str, Any]) -> UniConversation:
    sid = None
    try:
        if hasattr(session, "get"):
            sid = session.get("chat_session_id")
        if not sid:
            sid = get_random_string(12)
            try:
                session["chat_session_id"] = sid
            except Exception:
                # some session backends might be read-only
                pass

        user = None
        try:
            user_id = session.get("_auth_user_id") or session.get("user_id")
            if user_id:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                user = User.objects.filter(id=int(user_id)).first()
        except Exception:
            user = None

        if user:
            obj, _ = UniConversation.objects.get_or_create(session_id=sid, defaults={"user": user})
        else:
            obj, _ = UniConversation.objects.get_or_create(session_id=sid)
        return obj
    except Exception:
        logger.exception("fallback get/create conversation (sync)")
        sid = get_random_string(12)
        obj, _ = UniConversation.objects.get_or_create(session_id=sid)
        return obj


# Expose name expected by other modules (compat)
get_or_create_chat_session_for_sid_sync_async = _get_or_create_conversation_sync


@sync_to_async
def _save_message_to_db_sync(conversation_obj: UniConversation, sender: Any, message: str, msg_type: str = "text") -> Dict[str, Any]:
    """Persist a message synchronously (wrapped with sync_to_async by callers)."""
    sender_type = "user"
    sender_name = None
    try:
        if hasattr(sender, "pk"):
            sender_name = getattr(sender, "username", str(sender))
            sender_type = "user"
        else:
            s = (sender or "").strip()
            sender_name = s or "guest_user"
            lowered = s.lower()
            if lowered in ("unipick assistant", "bot"):
                sender_type = "bot"
            elif "admin" in lowered or lowered == "agent":
                sender_type = "agent"
            else:
                sender_type = "user"
    except Exception:
        sender_type = "user"
        sender_name = str(sender or "guest_user")

    try:
        msg = UniMessage.objects.create(
            conversation=conversation_obj,
            sender_type=sender_type,
            message_type=msg_type,
            content=message
        )
        conversation_obj.last_active = timezone.now()
        conversation_obj.save(update_fields=["last_active"])
        return {
            "sender": str(sender_name or "guest_user"),
            "message": message,
            "timestamp": getattr(msg, "timestamp").isoformat() if getattr(msg, "timestamp", None) else time_now_iso()
        }
    except Exception:
        logger.exception("failed to save UniMessage (sync)")
        return {
            "sender": str(sender_name or "guest_user"),
            "message": message,
            "timestamp": time_now_iso()
        }


async def save_message_db_async(conversation_obj: UniConversation, sender: Any, message: str, msg_type: str = "text") -> Dict[str, Any]:
    return await _save_message_to_db_sync(conversation_obj, sender, message, msg_type=msg_type)


async def get_last_messages_db_async(conversation_obj: UniConversation, limit: int = 50) -> List[Dict[str, Any]]:
    try:
        msgs = await sync_to_async(list)(conversation_obj.messages.order_by("-timestamp")[:limit])
        result: List[Dict[str, Any]] = []
        for m in reversed(msgs):
            result.append({
                "sender": m.sender_type,
                "message": m.content,
                "timestamp": getattr(m, "timestamp").isoformat() if getattr(m, "timestamp", None) else None,
                "message_id": getattr(m, "id", None)
            })
        return result
    except Exception:
        logger.exception("get_last_messages_db_async failed")
        return []


@sync_to_async
def _list_recent_sessions_sync(limit: int = 200) -> List[Dict[str, Any]]:
    try:
        qs = UniConversation.objects.order_by("-last_active")[:limit]
        return [
            {
                "session_id": s.session_id,
                "last_active": s.last_active.isoformat() if s.last_active else None,
                "username": (s.user.username if getattr(s, "user", None) else None),
                "needs_agent": s.needs_agent,
            } for s in qs
        ]
    except Exception:
        logger.exception("list_recent_sessions_sync failed")
        return []


async def list_recent_sessions_async(limit: int = 200) -> List[Dict[str, Any]]:
    return await _list_recent_sessions_sync(limit=limit)


# =========================================================
# ---------------- BOT SEND / USER SEND -------------------
# =========================================================

async def _send_payload(consumer, payload: Dict[str, Any], persist: bool = False, persist_sender: Any = None, persist_msg_type: str = "text"):
    try:
        payload.setdefault("message_id", _make_message_id())
        payload.setdefault("timestamp", time_now_iso())
        # ensure payload JSON serializable
        await consumer.send(json.dumps(payload))

        if persist and not getattr(consumer, "is_admin", False):
            conv = getattr(consumer, "session_obj", None)
            if conv is None:
                session = consumer.scope.get("session", {}) or {}
                conv = await _get_or_create_conversation_sync(session)
                consumer.session_obj = conv
            try:
                await _save_message_to_db_sync(conv, persist_sender or "UniPick Assistant", payload.get("message", ""), msg_type=persist_msg_type)
            except Exception:
                logger.exception("_send_payload: save failed")
    except Exception:
        logger.exception("_send_payload failed")


async def _send_bot_via_consumer(consumer, message: str, extra: Optional[Dict[str, Any]] = None):
    payload = {
        "type": "bot",
        "sender": "UniPick Assistant",
        "sender_name": "UniPick Assistant",
        "message": message,
    }
    if extra:
        payload["extra"] = extra
    await _send_payload(consumer, payload, persist=True, persist_sender="UniPick Assistant", persist_msg_type="text")


async def _send_user_via_consumer(consumer, sender_name: str, message: str):
    payload = {
        "type": "user",
        "sender": sender_name,
        "sender_name": sender_name,
        "message": message,
    }
    await _send_payload(consumer, payload, persist=False)


# =========================================================
# ---------------- Agent / Queue helpers ------------------
# =========================================================

async def _notify_admins_of_agent_request(consumer, session_id: str, username: str):
    try:
        async with PENDING_LOCK:
            queued = list(PENDING_AGENT_REQUESTS.keys())
            position = queued.index(session_id) + 1 if session_id in queued else len(queued)
        payload = {
            "type": "ring",
            "session_id": session_id,
            "username": username,
            "timestamp": time_now_iso(),
            "queue_position": position,
            "message": "🔔 User requests agent - ringing",
        }
        if consumer.channel_layer is not None:
            await consumer.channel_layer.group_send("support_admins", {
                "type": "admin_notify",
                "payload": payload
            })
    except Exception:
        logger.exception("_notify_admins_of_agent_request failed")


async def _notify_user_of_agent_update(consumer, session_id: str, message: str, extra: Optional[Dict[str, Any]] = None):
    try:
        room = f"chat_{session_id}"
        payload = {
            "type": "proxy.message",
            "from_admin": "system",
            "message": message,
            "admin": True,
            "session_id": session_id,
            "extra": extra or {}
        }
        if consumer.channel_layer is not None:
            await consumer.channel_layer.group_send(room, payload)
    except Exception:
        logger.exception("_notify_user_of_agent_update failed")


async def _start_agent_timeout_task(consumer, session_id: str):
    try:
        await asyncio.sleep(AGENT_AUTO_TIMEOUT)
        async with PENDING_LOCK:
            req = PENDING_AGENT_REQUESTS.get(session_id)
            if not req:
                return
            PENDING_AGENT_REQUESTS.pop(session_id, None)

        try:
            await _notify_user_of_agent_update(consumer, session_id, "⏱️ No agent accepted the request. Please try again later.")
            if consumer.channel_layer is not None:
                await consumer.channel_layer.group_send("support_admins", {
                    "type": "admin_notify",
                    "payload": {
                        "type": "agent_timeout",
                        "session_id": session_id,
                        "message": "Agent request timed out",
                        "timestamp": time_now_iso()
                    }
                })
            # clear DB flag
            try:
                await sync_to_async(lambda: UniConversation.objects.filter(session_id=session_id).update(needs_agent=False, last_active=timezone.now()))()
            except Exception:
                logger.exception("_start_agent_timeout_task: failed to clear needs_agent in DB")
        except Exception:
            logger.exception("_start_agent_timeout_task: notifications failed")
    except Exception:
        logger.exception("_start_agent_timeout_task failed")


async def push_agent_request(consumer, session_id: str, username: str) -> int:
    async with PENDING_LOCK:
        if session_id in PENDING_AGENT_REQUESTS:
            queued = list(PENDING_AGENT_REQUESTS.keys())
            return queued.index(session_id) + 1

        PENDING_AGENT_REQUESTS[session_id] = {
            "session_id": session_id,
            "username": username,
            "created_at": time_now_iso(),
        }
        queued = list(PENDING_AGENT_REQUESTS.keys())
        pos = queued.index(session_id) + 1

    try:
        await sync_to_async(lambda: UniConversation.objects.filter(session_id=session_id).update(needs_agent=True, last_active=timezone.now()))()
    except Exception:
        logger.exception("push_agent_request: failed to set needs_agent on UniConversation")

    await _notify_admins_of_agent_request(consumer, session_id, username)
    # spawn timeout; safe even in prod, because it's fire-and-forget
    asyncio.create_task(_start_agent_timeout_task(consumer, session_id))
    return pos


async def pop_agent_request(session_id: str) -> Optional[Dict[str, Any]]:
    async with PENDING_LOCK:
        popped = PENDING_AGENT_REQUESTS.pop(session_id, None)
    try:
        await sync_to_async(lambda: UniConversation.objects.filter(session_id=session_id).update(needs_agent=False, last_active=timezone.now()))()
    except Exception:
        logger.exception("pop_agent_request: failed to clear_needs_agent")
    return popped


# =========================================================
# ---------------- ADMIN DELEGATE --------------------------
# =========================================================

async def admin_receive_delegate(consumer, data: Dict[str, Any]):
    try:
        ttype = data.get("type")

        if ttype == "get_users":
            try:
                recent = await list_recent_sessions_async(limit=200)
            except Exception:
                recent = []
            await consumer.send(json.dumps({"type": "user_list", "users": recent}))
            return

        if ttype == "load_messages":
            session_id = data.get("session_id") or data.get("to")
            if not session_id:
                await consumer.send(json.dumps({"type": "error", "message": "Missing session_id"}))
                return
            s_obj = await sync_to_async(lambda: UniConversation.objects.filter(session_id=session_id).first())()
            if not s_obj:
                await consumer.send(json.dumps({"type": "chat_history", "session_id": session_id, "messages": []}))
                return
            msgs = await get_last_messages_db_async(s_obj, limit=500)
            await consumer.send(json.dumps({"type": "chat_history", "session_id": session_id, "messages": msgs}))
            return

        if ttype == "admin_message":
            to_session = data.get("to")
            message = data.get("message")
            if not to_session or not message:
                await consumer.send(json.dumps({"type": "error", "message": "Missing 'to' or 'message'"}))
                return
            room = f"chat_{to_session}"
            if consumer.channel_layer is not None:
                await consumer.channel_layer.group_send(room, {
                    "type": "proxy.message",
                    "from_admin": getattr(consumer, "admin_name", "agent"),
                    "message": message,
                    "session_id": to_session
                })
            try:
                s_obj = await sync_to_async(lambda: UniConversation.objects.filter(session_id=to_session).first())()
                if s_obj:
                    await _save_message_to_db_sync(s_obj, getattr(consumer, "admin_name", "agent"), message)
            except Exception:
                logger.exception("admin_message save failed")
            await consumer.send(json.dumps({"type": "admin_ack", "to": to_session, "message": "sent"}))
            return

        if ttype == "admin_broadcast":
            message = data.get("message")
            if not message:
                await consumer.send(json.dumps({"type": "error", "message": "Missing message"}))
                return
            recent = await sync_to_async(list)(UniConversation.objects.order_by("-last_active")[:200])
            for s in recent:
                room = f"chat_{s.session_id}"
                if consumer.channel_layer:
                    await consumer.channel_layer.group_send(room, {
                        "type": "proxy.message",
                        "from_admin": getattr(consumer, "admin_name", "agent"),
                        "message": message,
                        "session_id": s.session_id
                    })
            await consumer.send(json.dumps({"type": "admin_ack", "message": "broadcast_sent"}))
            return

        if ttype == "agent_action":
            action = data.get("action")
            session_id = data.get("session_id")
            admin_name = getattr(consumer, "admin_name", consumer.scope.get("user").username if consumer.scope.get("user") else "agent")
            if not session_id or action not in ("allow", "decline", "wait"):
                await consumer.send(json.dumps({"type": "error", "message": "Missing session_id or invalid action"}))
                return
            popped = await pop_agent_request(session_id)
            if action == "allow":
                msg_to_user = f"🟢 Agent {admin_name} has connected with you."
                await _notify_user_of_agent_update(consumer, session_id, msg_to_user, extra={"action": "allow", "agent": admin_name})
                await consumer.send(json.dumps({"type": "admin_system", "message": f"Allowed session {session_id}", "session_id": session_id}))
                return
            if action == "decline":
                msg_to_user = f"❌ Agent {admin_name} cannot take this now. Please try again."
                await _notify_user_of_agent_update(consumer, session_id, msg_to_user, extra={"action": "decline", "admin": admin_name})
                if consumer.channel_layer:
                    await consumer.channel_layer.group_send("support_admins", {
                        "type": "admin_notify",
                        "payload": {"type": "agent_declined", "session_id": session_id, "admin": admin_name}
                    })
                await consumer.send(json.dumps({"type": "admin_system", "message": f"Declined session {session_id}"}))
                return
            if action == "wait":
                await _notify_user_of_agent_update(consumer, session_id, f"⏳ An agent ({admin_name}) will join shortly. Please wait...", extra={"action": "wait", "admin": admin_name})
                if consumer.channel_layer:
                    await consumer.channel_layer.group_send("support_admins", {
                        "type": "admin_notify",
                        "payload": {"type": "agent_wait", "session_id": session_id, "admin": admin_name}
                    })
                await consumer.send(json.dumps({"type": "admin_system", "message": f"Marked session {session_id} as waiting"}))
                return

        if ttype == "admin_typing":
            session_id = data.get("session_id")
            action = data.get("action")  # 'start' | 'stop'
            admin_name = getattr(consumer, "admin_name", consumer.scope.get("user").username if consumer.scope.get("user") else "agent")
            if session_id and action in ("start", "stop"):
                if consumer.channel_layer:
                    await consumer.channel_layer.group_send(f"chat_{session_id}", {
                        "type": "proxy.message",
                        "from_admin": admin_name,
                        "message": "__typing__",
                        "admin": True,
                        "session_id": session_id,
                        "extra": {"typing": action}
                    })
                await consumer.send(json.dumps({"type": "admin_system", "message": f"Sent typing {action} to {session_id}"}))
                return

        await consumer.send(json.dumps({"type": "error", "message": "Unknown admin action"}))
    except Exception:
        logger.exception("admin_receive_delegate failed")
        try:
            await consumer.send(json.dumps({"type": "error", "message": "internal admin error"}))
        except Exception:
            pass


# =========================================================
# ---------------- CUSTOMER HANDLER -----------------------
# =========================================================

async def handle_customer_message(consumer, data: Dict[str, Any]):
    """
    Main customer message handler used by consumers via attach_to_consumer.
    Contains full flow logic (track/cancel/return/replace).
    """
    try:
        ttype = data.get("type")
        user = consumer.scope.get("user")
        sender_name = user.username if (user and getattr(user, "is_authenticated", False)) else "Guest"

        # Ensure session exists (best-effort)
        if not getattr(consumer, "session_obj", None):
            try:
                session = consumer.scope.get("session", {}) or {}
                consumer.session_obj = await _get_or_create_conversation_sync(session)
                consumer.room_name = f"chat_{consumer.session_obj.session_id}"
                if consumer.channel_layer:
                    await consumer.channel_layer.group_add(consumer.room_name, consumer.channel_name)
            except Exception:
                logger.debug("could not create session on message handler startup", exc_info=True)

        # Persist & broadcast incoming message if present
        if "message" in data and data.get("message") is not None and str(data.get("message")).strip() != "":
            try:
                await _save_message_to_db_sync(consumer.session_obj, sender_name, data.get("message"), msg_type="text")
            except Exception:
                logger.exception("failed to persist incoming message")

            if getattr(consumer, "room_name", None) and consumer.channel_layer:
                await consumer.channel_layer.group_send(consumer.room_name, {
                    "type": "proxy.message",
                    "from_user": sender_name,
                    "message": data.get("message"),
                    "session_id": consumer.session_obj.session_id
                })

            if consumer.channel_layer and consumer.session_obj:
                await consumer.channel_layer.group_send("support_admins", {
                    "type": "user_activity",
                    "session_id": consumer.session_obj.session_id,
                    "username": sender_name,
                    "message": data.get("message"),
                })

        # Structured events fallback
        if ttype in ("bank_form", "qr_upload", "get_saved_methods",
                     "use_saved_method", "request_bank_form", "request_qr_form"):
            if hasattr(consumer, "_handle_structured_event"):
                await consumer._handle_structured_event(ttype, data, user)
            else:
                if ttype == "request_bank_form":
                    await _send_bot_via_consumer(consumer, "Please provide bank details (account, IFSC).")
                elif ttype == "request_qr_form":
                    await _send_bot_via_consumer(consumer, "Please upload your QR screenshot.")
            return

        # Typing indicator
        if ttype == "typing":
            action = data.get("action")
            if action in ("start", "stop") and consumer.channel_layer and getattr(consumer, "session_obj", None):
                await consumer.channel_layer.group_send("support_admins", {
                    "type": "admin_notify",
                    "payload": {
                        "type": "user_typing",
                        "session_id": consumer.session_obj.session_id,
                        "username": sender_name,
                        "action": action,
                        "timestamp": time_now_iso()
                    }
                })
            return

        text = (data.get("message") or "").strip()

        # init/connect/ping -> send history + greeting
        if text == "":
            if ttype in ("init", "connect", "ping"):
                if not getattr(consumer, "session_obj", None):
                    try:
                        session = consumer.scope.get("session", {}) or {}
                        consumer.session_obj = await _get_or_create_conversation_sync(session)
                        consumer.room_name = f"chat_{consumer.session_obj.session_id}"
                        if consumer.channel_layer:
                            await consumer.channel_layer.group_add(consumer.room_name, consumer.channel_name)
                    except Exception:
                        logger.debug("could not ensure session for init event", exc_info=True)

                try:
                    hist = []
                    if getattr(consumer, "session_obj", None):
                        hist = await get_last_messages_db_async(consumer.session_obj, limit=50)
                    await consumer.send(json.dumps({"type": "history", "messages": hist}))
                except Exception:
                    logger.exception("failed to send history on init")

                try:
                    await _send_bot_via_consumer(consumer, f"Hello {sender_name}! I'm UniPick Assistant — how can I help you today?")
                except Exception:
                    logger.exception("failed to send welcome on init")
            return

        lowered = text.lower()

        # If a return flow is active
        if getattr(consumer, "pending_return", None):
            if hasattr(consumer, "_handle_return_flow"):
                await consumer._handle_return_flow(lowered, text, user)
            else:
                ctx = consumer.pending_return
                async def send_bot(msg, extra=None):
                    await _send_bot_via_consumer(consumer, msg, extra)
                updated = await ReturnService.handle_flow(step=ctx.get("step"), lowered=lowered, raw_text=text, ctx=ctx, user=user, send_bot=send_bot)
                consumer.pending_return = updated if updated else None
            return

        # If a replace flow is active
        if getattr(consumer, "pending_replace", None):
            if not getattr(consumer, "replace_handler", None):
                consumer.replace_handler = ReplaceFlowHandler(consumer, user)
            new_ctx = await consumer.replace_handler.handle(consumer.pending_replace, lowered, text)
            consumer.pending_replace = new_ctx
            if new_ctx and new_ctx.get("finished"):
                consumer.pending_replace = None
                consumer.replace_handler = None
            return

        # Simple greetings
        if lowered in ("hi", "hello", "hey"):
            await _send_bot_via_consumer(consumer, f"Hello {sender_name}! How can I help you today?")
            return

        # Agent/human request
        if lowered in ("agent", "admin"):
            await _send_bot_via_consumer(consumer, "🔔 Connecting you to a human agent... Please wait.")
            if consumer.channel_layer and getattr(consumer, "session_obj", None):
                pos = await push_agent_request(consumer, consumer.session_obj.session_id, sender_name)
                await _send_bot_via_consumer(consumer, f"You're in queue position #{pos}. We'll notify you when an agent responds.")
            return

        # TRACK (list recent orders)
        if lowered == "track":
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Please login to track orders.")
                return
            orders = await sync_to_async(list)(Order.objects.filter(user=user).order_by("-created_at")[:10])
            if not orders:
                await _send_bot_via_consumer(consumer, "No recent orders found.")
                return
            msg = "📦 Your recent orders:\n"
            for o in orders:
                msg += f"• Order #{o.id} — {o.status}\n"
            msg += "Type `track order <id>` to see details."
            await _send_bot_via_consumer(consumer, msg)
            return

        # TRACK ORDER <ID>
        if lowered.startswith("track order "):
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Please login to use this command.")
                return
            try:
                m = re.search(r"track order (\d+)", lowered)
                if not m:
                    raise ValueError("Invalid format")
                oid = int(m.group(1))
                order = await sync_to_async(lambda: Order.objects.prefetch_related("items__product").get(id=oid, user=user))()
            except Exception:
                await _send_bot_via_consumer(consumer, "❌ Order not found.")
                return
            items = await sync_to_async(list)(OrderItem.objects.filter(order=order).select_related("product").values("product__name", "quantity", "price"))
            msg = f"📦 Order #{order.id}\n• Status: {order.status}\n"
            if hasattr(order, "created_at") and order.created_at:
                msg += f"• Ordered On: {order.created_at.strftime('%d %b %Y, %I:%M %p')}\n"
            if getattr(order, "tracking_id", None):
                msg += f"🚚 Tracking ID: {order.tracking_id}\n"
            msg += "\n🛍 Items:\n"
            for it in items:
                msg += f"• {it['product__name']} (x{it['quantity']}) — Rs.{it['price']}\n"
            await _send_bot_via_consumer(consumer, msg)
            return

        # CANCEL (list cancellable orders)
        if lowered == "cancel":
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Login required.")
                return
            orders = await sync_to_async(list)(Order.objects.filter(user=user, status__in=["Pending", "Confirmed"]))
            if not orders:
                await _send_bot_via_consumer(consumer, "No cancellable orders available.")
                return
            msg = "🧾 Select order to cancel:\n"
            for o in orders:
                msg += f"• Order #{o.id} — {o.status}\n"
            msg += "Type: cancel order <id>"
            await _send_bot_via_consumer(consumer, msg)
            return

        # CANCEL ORDER <ID>
        if lowered.startswith("cancel order "):
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Login required.")
                return
            try:
                m = re.search(r"cancel order (\d+)", lowered)
                if not m:
                    raise ValueError("Invalid format")
                oid = int(m.group(1))
                order = await sync_to_async(lambda: Order.objects.get(id=oid, user=user))()
            except Exception:
                await _send_bot_via_consumer(consumer, "❌ Invalid order.")
                return
            if order.status not in ["Pending", "Confirmed"]:
                await _send_bot_via_consumer(consumer, "⚠️ Order cannot be cancelled now.")
                return
            try:
                await sync_to_async(ReturnRequest.objects.create)(user=user, order=order, reason="Cancelled via chat")
            except Exception:
                logger.exception("failed to create ReturnRequest record")
            order.status = "Cancelled"
            await sync_to_async(order.save)()
            await _send_bot_via_consumer(consumer, f"✅ Order #{oid} cancelled successfully.")
            return

        # RETURN (list orders)
        if lowered == "return":
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Login to request a return.")
                return
            orders = await sync_to_async(list)(Order.objects.filter(user=user).order_by("-created_at")[:10])
            if not orders:
                await _send_bot_via_consumer(consumer, "No orders found.")
                return
            msg = "📦 Your orders:\n"
            for o in orders:
                msg += f"• #{o.id} — {o.status}\n"
            msg += "Type: return order <id>"
            await _send_bot_via_consumer(consumer, msg)
            return

        # RETURN ORDER <ID>
        if lowered.startswith("return order "):
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Login required.")
                return
            try:
                m = re.search(r"return order (\d+)", lowered)
                if not m:
                    raise ValueError("Invalid format")
                oid = int(m.group(1))
                order = await sync_to_async(lambda: Order.objects.prefetch_related("items__product").get(id=oid, user=user))()
            except Exception:
                await _send_bot_via_consumer(consumer, "❌ Invalid order ID.")
                return
            if str(order.status).lower().strip() != "delivered":
                await _send_bot_via_consumer(consumer, f"⚠️ Only delivered orders can be returned. Current: {order.status}")
                return
            items = await sync_to_async(list)(OrderItem.objects.filter(order=order).values("id", "product__name", "quantity", "price"))
            if not items:
                await _send_bot_via_consumer(consumer, "⚠️ No items found in this order to return.")
                return
            consumer.pending_return = {"order_id": oid, "items_list": items, "step": "product_selection", "user_id": (user.id if user else None)}
            msg = "📦 Select product to return:\n"
            for i, it in enumerate(items, 1):
                msg += f"{i}. {it['product__name']} (x{it['quantity']}) — Rs.{it['price']}\n"
            msg += "Reply with number or name."
            await _send_bot_via_consumer(consumer, msg)
            return

        # REPLACE (list orders)
        if lowered == "replace":
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Login to request a replacement.")
                return
            orders = await sync_to_async(list)(Order.objects.filter(user=user).order_by("-created_at")[:10])
            msg = "🔁 Your orders:\n"
            for o in orders:
                msg += f"• #{o.id} — {o.status}\n"
            msg += "Type: replace order <id>"
            await _send_bot_via_consumer(consumer, msg)
            return

        # REPLACE ORDER <ID>
        if lowered.startswith("replace order "):
            if not (user and getattr(user, "is_authenticated", False)):
                await _send_bot_via_consumer(consumer, "🔐 Login required.")
                return
            m = re.search(r"replace order (\d+)", lowered)
            if not m:
                await _send_bot_via_consumer(consumer, "❌ Invalid format. Use: replace order <id>")
                return
            oid = int(m.group(1))
            if not getattr(consumer, "replace_handler", None):
                consumer.replace_handler = ReplaceFlowHandler(consumer, user)
            # If your ReplaceFlowHandler.start_replace_flow returns (ctx, err)
            try:
                ctx_err = await consumer.replace_handler.start_replace_flow(oid)
                # support both (ctx, err) or result dict return styles
                if isinstance(ctx_err, tuple) and len(ctx_err) == 2:
                    ctx, err = ctx_err
                else:
                    ctx, err = (ctx_err, None)
            except Exception as e:
                logger.exception("start_replace_flow failed")
                await _send_bot_via_consumer(consumer, "❌ Could not start replacement flow.")
                consumer.replace_handler = None
                return

            if err:
                await _send_bot_via_consumer(consumer, err)
                consumer.replace_handler = None
                return
            consumer.pending_replace = ctx
            items = ctx.get("items") or []
            msg = "🔁 Select product to replace:\n"
            for i, it in enumerate(items, 1):
                pname = it.get("product__name") if isinstance(it, dict) else getattr(it, "product__name", str(it))
                price = it.get("price") if isinstance(it, dict) else getattr(it, "price", "0.00")
                msg += f"{i}. {pname} — Rs.{price}\n"
            await _send_bot_via_consumer(consumer, msg)
            return

        # fallback
        await _send_bot_via_consumer(consumer, "Sorry, I didn’t understand that. Try:\n• track\n• cancel\n• return\n• replace")
    except Exception:
        logger.exception("handle_customer_message failed")
        try:
            await _send_bot_via_consumer(consumer, "⚠️ Something went wrong processing your message. Please try again.")
        except Exception:
            pass


# =========================================================
# ---------------- ATTACH TO CONSUMER ---------------------
# =========================================================

def attach_to_consumer(consumer):
    """
    Attach chatbot helpers onto an ASGI consumer instance.
    Example in consumer.connect():
        import support.chatbot as chatbot
        chatbot.attach_to_consumer(self)
    """
    import types

    consumer.chatbot = types.SimpleNamespace()
    consumer.chatbot.handle_customer_message = lambda data: handle_customer_message(consumer, data)

    consumer._send_bot = lambda message, extra=None: _send_bot_via_consumer(consumer, message, extra)
    consumer._send_user = lambda sender_name, message: _send_user_via_consumer(consumer, sender_name, message)

    consumer._admin_delegate = lambda data: admin_receive_delegate(consumer, data)
    consumer._proxy_delegate = lambda event: proxy_message_delegate(consumer, event)

    logger.debug("chatbot attached to consumer successfully!")


# =========================================================
# ---------------- PROXY / INTENT ENGINE ------------------
# =========================================================

async def proxy_message_delegate(consumer, event):
    """
    Convert channel-layer events into consistent websocket payloads.
    """
    try:
        payload = {
            "type": "system",
            "message": event.get("message"),
            "timestamp": timezone.now().isoformat(),
            "sender": event.get("from_admin") or event.get("from_user") or event.get("sender") or "unknown",
            "session_id": event.get("session_id")
        }
        if event.get("from_admin"):
            payload["type"] = "agent"
            payload["sender"] = event.get("from_admin")
        elif event.get("from_user"):
            payload["type"] = "user"
            payload["sender"] = event.get("from_user")
        await consumer.send(json.dumps(payload))
    except Exception:
        logger.exception("proxy_message_delegate failed")


def detect_intent(message: str) -> str:
    msg = (message or "").lower()
    if any(w in msg for w in ("hi", "hello", "hey")):
        return "greeting"
    if any(w in msg for w in ("return", "refund", "defective", "wrong item")):
        return "return"
    if any(w in msg for w in ("replace", "exchange")):
        return "replacement"
    if any(w in msg for w in ("track", "order", "status")):
        return "order_status"
    if any(w in msg for w in ("agent", "human", "support")):
        return "agent"
    return "fallback"


class ChatbotEngine:
    """
    Lightweight intent-based wrapper exposing process(user, message) -> Dict reply.
    Keeps use of ReturnService / ReplaceFlowHandler consistent with existing code.
    """

    @staticmethod
    async def process(user, message: str) -> Dict[str, Any]:
        try:
            intent = detect_intent(message or "")
            if intent == "greeting":
                return {"reply": f"Hello {getattr(user, 'username', 'there')}! How can I help?", "extra": {"intent": "greeting"}}
            if intent == "agent":
                return {"reply": "Connecting you to an agent...", "extra": {"intent": "agent"}}
            if intent == "order_status":
                resp = await ChatbotEngine._handle_order_status(user, message)
                return resp
            if intent == "return":
                resp = await ChatbotEngine._handle_return_flow(user, message)
                return resp
            if intent == "replacement":
                resp = await ChatbotEngine._handle_replacement_flow(user, message)
                return resp
            return {"reply": "Sorry, I didn't understand. Try: track / cancel / return / replace", "extra": {"intent": "fallback"}}
        except Exception:
            logger.exception("ChatbotEngine.process failed")
            return {"reply": "Sorry, something went wrong.", "extra": {"intent": "error"}}

    @staticmethod
    async def _handle_order_status(user, message: str) -> Dict[str, Any]:
        if not user or not getattr(user, "id", None):
            return {"reply": "Please login to view your order status.", "extra": {"intent": "order_status"}}
        order_id = None
        match = re.search(r"\b(\d{3,10})\b", message or "")
        if match:
            order_id = match.group(1)
        if not order_id:
            return {"reply": "Please share your Order ID to check the order status.", "extra": {"intent": "order_status"}}
        order = await sync_to_async(lambda: Order.objects.filter(id=order_id, user=user).first())()
        if not order:
            return {"reply": f"Could not find any order with ID {order_id}.", "extra": {"intent": "order_status"}}
        status = getattr(order, "status", "Processing")
        return {"reply": f"Your order {order_id} is currently {status}.", "extra": {"intent": "order_status", "order_id": order_id, "status": status}}

    @staticmethod
    async def _handle_return_flow(user, message: str) -> Dict[str, Any]:
        try:
            reply, extra = await ReturnService.process(user, message)
            return {"reply": reply, "extra": {"intent": "return", **(extra or {})}}
        except Exception:
            logger.exception("Return flow failed")
            return {"reply": "Sorry, I couldn't start the return request.", "extra": {"intent": "return", "error": True}}

    @staticmethod
    async def _handle_replacement_flow(user, message: str) -> Dict[str, Any]:
        try:
            result = await ReplaceFlowHandler.process(user, message)
            if isinstance(result, dict):
                return {"reply": result.get("reply", "Replacement initiated."), "extra": {"intent": "replacement", **result.get("extra", {})}}
            # fallback
            return {"reply": "Replacement initiated.", "extra": {"intent": "replacement"}}
        except Exception:
            logger.exception("Replacement flow failed")
            return {"reply": "Sorry, I couldn’t process the replacement request.", "extra": {"intent": "replacement", "error": True}}

# End of file
