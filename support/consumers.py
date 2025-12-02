# support/consumers.py
import json
import logging
import uuid
import asyncio
import re
from datetime import timedelta
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.shortcuts import get_object_or_404
from django.utils import timezone
from shop.models import Order, OrderItem, Product

# Import your custom modules
from .chatbot import ChatbotEngine
from .return_handler import ReturnService
from .replace_handler import ReplaceFlowHandler
from .admin_queue import AdminQueue
from .models import UniConversation

logger = logging.getLogger(__name__)

class SupportChatConsumer(AsyncWebsocketConsumer):

    # --- Database Helpers ---
    @database_sync_to_async
    def get_or_create_conversation(self, session_id):
        active_user = self.scope['user'] if self.scope['user'].is_authenticated else None
        try:
            convo = UniConversation.objects.get(session_id=session_id)
            convo.last_active = timezone.now()
            if not convo.customer and active_user:
                convo.customer = active_user
            convo.save()
        except UniConversation.DoesNotExist:
            convo = UniConversation.objects.create(
                session_id=session_id,
                customer=active_user,
                status='bot_active',
                last_active=timezone.now()
            )
        return convo

    @database_sync_to_async
    def update_conversation_status(self, session_id, status, agent=None):
        update_fields = {'status': status, 'last_active': timezone.now()}
        if agent:
            update_fields['agent'] = agent
        UniConversation.objects.filter(session_id=session_id).update(**update_fields)

    @database_sync_to_async
    def save_message(self, convo, sender_type, message):
        convo.messages.create(
            sender_type=sender_type,
            content=message,
            timestamp=timezone.now()
        )
        convo.last_active = timezone.now()
        convo.save()

    @database_sync_to_async
    def get_order_items_for_flow(self, order):
        try:
            items_queryset = order.items.select_related('product').all()
            item_data = [
                {
                    "id": item.id,
                    "product__name": item.product.name,
                    "quantity": item.quantity,
                    "price": str(item.price),
                    "image": getattr(getattr(item.product, 'image', None), 'url', None)
                }
                for item in items_queryset
            ]
            return item_data
        except Exception as e:
            logger.error(f"Error fetching order items for Order {getattr(order, 'id', '<unknown>')}: {e}")
            return []

    @database_sync_to_async
    def get_user_orders_with_items(self, user, limit=50):
        out = []
        try:
            qs = Order.objects.filter(user=user).order_by('-created_at').prefetch_related('items__product')[:limit]
            for o in qs:
                items = []
                try:
                    for oi in o.items.all():
                        prod = getattr(oi, 'product', None)
                        items.append({
                            'id': oi.id,
                            'product__name': getattr(prod, 'name', 'Item') if prod else 'Item',
                            'quantity': getattr(oi, 'quantity', 1),
                            'price': str(getattr(oi, 'price', 0)),
                            'image': getattr(getattr(prod, 'image', None), 'url', None) if prod else None
                        })
                except Exception:
                    items = []
                out.append({
                    'order_id': o.id,
                    'status': getattr(o, 'status', 'Unknown'),
                    'created_at': getattr(o, 'created_at', None),
                    'total': str(getattr(o, 'total', getattr(o, 'amount', 0))),
                    'items': items
                })
        except Exception:
            logger.exception('get_user_orders_with_items failed')
        return out

    @database_sync_to_async
    def get_order_for_flow(self, user, order_id):
        try:
            order = Order.objects.get(id=order_id, user=user)
            return {
                'order_id': order.id,
                'status': getattr(order, 'status', 'Unknown'),
                'created_at': getattr(order, 'created_at', None),
                'delivery_date': getattr(order, 'delivery_date', None),
                'total': str(getattr(order, 'total', getattr(order, 'amount', 0))),
            }
        except Order.DoesNotExist:
            return None

    @database_sync_to_async
    def cancel_order(self, user, order_id):
        try:
            order = Order.objects.get(id=order_id, user=user)
            if order.status in ['pending', 'processing']:
                order.status = 'cancelled'
                order.save()
                return True
            return False
        except Order.DoesNotExist:
            return False

    # --- Utility Methods ---
    async def send_status_update(self, status_message):
        await self.send(text_data=json.dumps({
            "type": "status_update",
            "status": status_message
        }))

    async def send_bot(self, message, extra=None):
        await self.save_message(self.convo, 'bot', message)
        payload = {"type": "bot", "sender": "bot", "message": message}
        if extra:
            payload.update(extra)
        await self.send(text_data=json.dumps(payload))
        await self.channel_layer.group_send(
            "admin_queue",
            {
                "type": "conversation.bot_reply",
                "session_id": self.session_id,
                "message": "New bot reply. Check history."
            }
        )

    # --- FLOW INITIATION WITH RULES ---
    async def initiate_flow_from_command(self, action, order_id):
        if not self.user.is_authenticated:
            await self.send_bot("Please log in to proceed with this action.")
            return

        order_data = await self.get_order_for_flow(self.user, order_id)
        if not order_data:
            await self.send_bot(f"❌ Order #{order_id} not found or you don't have permission.")
            self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
            return

        # ----- CANCEL LOGIC -----
        if action == "cancel":
            if order_data['status'] not in ['pending', 'processing']:
                await self.send_bot(
                    f"⚠️ Order #{order_id} cannot be cancelled. Current status: {order_data['status'].capitalize()}.\n"
                    "You can only cancel orders that are pending or processing."
                )
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
                return
            is_cancelled = await self.cancel_order(self.user, order_id)
            if is_cancelled:
                await self.send_bot(f"✅ Order #{order_id} has been successfully CANCELLED.")
            else:
                # This branch rarely occurs, but keep informative message
                await self.send_bot(f"⚠️ Unable to cancel Order #{order_id}. Please contact an agent for help.")
            self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
            return

        # ----- RETURN / REPLACE LOGIC -----
        if action in ("return", "replace"):
            try:
                order = await database_sync_to_async(Order.objects.get)(id=order_id, user=self.user)
            except Order.DoesNotExist:
                await self.send_bot(f"❌ Order #{order_id} not found or you don't have permission.")
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
                return

            # Must be delivered
            if getattr(order, "status", "").lower() != 'delivered':
                await self.send_bot(
                    f"⚠️ Cannot {action} Order #{order_id} because it is not delivered yet. Current status: {getattr(order, 'status', 'Unknown').capitalize()}."
                )
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
                return

            # Use delivery_date when available, otherwise fall back to created_at
            delivery_ref = getattr(order, "delivery_date", None) or getattr(order, "created_at", None)
            if not delivery_ref:
                await self.send_bot(
                    f"⚠️ Cannot process {action} for Order #{order_id} because delivery date information is missing. Please contact an agent."
                )
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
                return

            age = timezone.now() - delivery_ref
            if age > timedelta(days=14):
                await self.send_bot(
                    f"⚠️ Cannot {action} Order #{order_id} as it is past the 14-day return/replacement period (delivered on {delivery_ref.strftime('%b %d, %Y')})."
                )
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
                return

            order_items = await self.get_order_items_for_flow(order)
            if not order_items:
                await self.send_bot(f"❌ Order #{order_id} has no returnable/replaceable items.")
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
                return

            # Update context for allowed flow
            self.ctx.update({
                "flow": action,
                "step": "product_selection",
                "order_id": order_id,
                "user_id": self.user.id,
                "items": order_items
            })
            await self.send_bot(f"Starting {action.capitalize()} process for **Order #{order_id}**. Please select the item you wish to {action}.")

            try:
                if action == "return":
                    self.ctx = await ReturnService.handle_flow('product_selection', '', '', self.ctx, self.user, self.send_bot)
                else:
                    self.ctx = await ReplaceFlowHandler.handle_flow('product_selection', '', '', self.ctx, self.user, self.send_bot)
            except Exception as e:
                logger.error(f"FATAL ERROR in {action.capitalize()}FlowHandler: {e}", exc_info=True)
                await self.send_bot(f"🚨 An internal error occurred while trying to start the {action} process. Please contact an agent.")
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}

    # --- Consumer Lifecycle ---
    async def connect(self):
        self.user = self.scope.get("user")
        self.ctx = self.scope['session'].get('chat_context', {"flow": "bot_active", "step": None, "agent_id": None})

        self.session_id = str(uuid.uuid4())
        self.room_name = f"chat_{self.session_id}"

        await self.channel_layer.group_add(self.room_name, self.channel_name)
        await self.accept()

        self.convo = await self.get_or_create_conversation(self.session_id)

        # Dynamic greeting using actual user first name if available
        user_name = "there"
        if self.user.is_authenticated and hasattr(self.user, 'first_name') and self.user.first_name:
            user_name = self.user.first_name

        welcome_message = (
            f"Hi, {user_name}! 👋 I’m UniPick Assistant (v2.1.1).\n\n"
            "I can currently help you with your orders:\n"
            "- **Return** an order\n"
            "- **Replace** an order\n"
            "- **Cancel** an order\n"
            "- **Track** your order\n"
            "- **Agent** – connect with a human via message\n\n"
            "ℹ️ Tip: A call button is available in my second version if you want to speak directly, "
            "but for now I can connect you to an admin via chat.\n\n"
            "Please type one of the above commands to continue. 😊"
        )

        await self.send(text_data=json.dumps({
            "type": "connected",
            "message": welcome_message,
            "session_id": self.session_id
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_name, self.channel_name)

        if self.ctx.get("flow") in ("agent_wait", "IVR_ACTIVE", "RINGING"):
            AdminQueue.remove(self.session_id)
            await self.channel_layer.group_send(
                "admin_queue",
                {"type": "queue_update", "queue": AdminQueue.list()}
            )

        await self.update_conversation_status(self.session_id, 'closed')

    async def handle_request_call(self, data):
        if self.ctx.get("flow") != "bot_active":
            await self.send_bot(f"A request is already active. Current status: {self.ctx['flow']}")
            return

        self.ctx["flow"] = "RINGING"
        await self.send_status_update("Ringing...")

        username = getattr(self.user, "username", "Guest")

        position = AdminQueue.add(self.session_id, username, source='phonecall')

        await self.channel_layer.group_send(
            "admin_queue",
            {
                "type": "call.queue_alert",
                "session_id": self.session_id,
                "customer_name": username,
                "is_call": True
            }
        )

        await self.channel_layer.group_send(
            "admin_queue",
            {"type": "queue_update", "queue": AdminQueue.list()}
        )

        await asyncio.sleep(3)

        self.ctx["flow"] = "IVR_ACTIVE"
        await self.update_conversation_status(self.session_id, 'ivr_active')
        await self.send_status_update("Connected to IVR Bot")

        ivr_message = "नमस्ते, यहाँ तपाईंको डिजिटल सहयोगका लागि IVR सेवामा स्वागत छ। यदि तपाईं मानव एजेन्टसँग कुरा गर्न चाहनुहुन्छ भने, कृपया **'agent'** टाइप गर्नुहोस्। अन्यथा, हामी तपाईंलाई मद्दत गर्न यहाँ छौं।"
        await self.send_bot(ivr_message)

    # --- Message Handler ---
    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data)
        except Exception:
            await self.send_bot("Invalid message.")
            return

        if data.get("sender") in ("bot", "admin", "agent"):
            return

        msg = data.get("message", "") or ""
        await self.save_message(self.convo, 'user', msg)

        action = data.get("action")
        lowered = msg.lower().strip()

        # 1. CHECK FOR DIRECT COMMAND TO START FLOW (e.g., 'return 45', 'track 12')
        match_flow_command = re.match(r'(return|replace|track|cancel)\s+(order\s+)?(\d+)', lowered)

        if match_flow_command:
            action_type = match_flow_command.group(1)
            order_id_str = match_flow_command.group(3)
            if self.user.is_authenticated:
                await self.initiate_flow_from_command(action_type, int(order_id_str))
            else:
                await self.send_bot("Please log in to proceed with tracking/management features.")
            return  # CRITICAL: Stop further processing in receive

        # 2. HANDLE REQUEST_CALL ACTION
        if action == "request_call":
            await self.handle_request_call(data)
            return

        # 3. AGENT TRANSFER LOGIC (If agent connected, bypass everything else)
        if self.ctx.get("flow") == "agent_connected":
            await self.channel_layer.group_send(
                f"admin_chat_{self.ctx['agent_id']}",
                {
                    "type": "user.message_proxy",
                    "session_id": self.session_id,
                    "username": getattr(self.user, "username", "Guest"),
                    "message": msg
                }
            )
            return

        # 4. AGENT TRANSFER LOGIC (User requesting agent or existing wait)
        is_agent_request = lowered in ("agent", "agent type agent", "speak to agent", "human")

        if self.ctx.get("flow") == "agent_wait":
            username = getattr(self.user, "username", "Guest")
            if lowered in ("wait", "status", "check status", "where am i", "queue status"):
                position = AdminQueue.add(self.session_id, username)
                status_message = f"You are currently **#{position}** in the queue. Please continue to wait."
                await self.send_bot(status_message)
            else:
                await self.send_bot("Your request is in the queue. Please wait for an agent or type 'status'.")
            return

        if is_agent_request:
            if self.ctx.get("flow") in ("IVR_ACTIVE", "bot_active", "RINGING"):
                self.ctx["flow"] = "agent_wait"
                username = getattr(self.user, "username", "Guest")

                await self.update_conversation_status(self.session_id, 'waiting')

                position = AdminQueue.add(self.session_id, username)

                await self.channel_layer.group_send(
                    "admin_queue",
                    {"type": "queue_update", "queue": AdminQueue.list()}
                )

                message = f"💬 Connecting you to the next available agent. You are **#{position}** in the queue. Please wait."
                await self.send_bot(message)
                return

        # 5. CONTINUE EXISTING RETURN/REPLACE FLOWS
        current_flow = self.ctx.get("flow")
        current_step = self.ctx.get("step")

        if current_flow in ("return", "replace"):
            try:
                # Sub-flow check for structured data (e.g., bank/qr data)
                if current_flow == "return" and lowered in ("bank_form", "qr_upload", "use_saved_method"):
                    # NOTE: This part assumes your ReturnService has a handle_structured method
                    self.ctx = await ReturnService.handle_structured(
                        lowered, data, self.ctx, self.user, self.send_bot
                    )

                elif current_flow == "return":
                    self.ctx = await ReturnService.handle_flow(
                        current_step, lowered, msg, self.ctx, self.user, self.send_bot
                    )

                elif current_flow == "replace":
                    # Calling the CORRECTED static handler
                    self.ctx = await ReplaceFlowHandler.handle_flow(
                        current_step, lowered, msg, self.ctx, self.user, self.send_bot
                    )

            except Exception as e:
                logger.error(f"FATAL ERROR while continuing {current_flow.capitalize()}FlowHandler at step {current_step}: {e}", exc_info=True)
                await self.send_bot(f"🚨 An internal error occurred while processing your {current_flow} request. The flow has been reset. Please contact an agent.")
                self.ctx = None

            # Reset flow if handler returns None (flow completed/cancelled/failed)
            if self.ctx is None:
                self.ctx = {"flow": "bot_active", "step": None, "agent_id": None}
            return

        # 6. BOT FLOW COMMANDS (if flow is 'bot_active' or awaiting input)
        # Handle standalone Order ID input after initial command
        if current_flow == "awaiting_order_id_input" and lowered.isdigit():
            order_id = int(lowered)
            action_type = self.ctx.get("pending_action")

            if action_type and self.user.is_authenticated:
                await self.initiate_flow_from_command(action_type, order_id)
            else:
                await self.send_bot("Please log in and/or provide a valid order ID.")

            self.ctx["flow"] = "bot_active"
            self.ctx["pending_action"] = None
            return

        if current_flow == "bot_active":

            # Unified Command Handler (Return/Replace/Track/Cancel)
            if lowered in ("return", "replace", "track", "cancel"):
                if not self.user.is_authenticated:
                    await self.send_bot("Please log in to continue.")
                    return

                user_orders = await self.get_user_orders_with_items(self.user)

                if not user_orders:
                    await self.send_bot(f"You have no recent orders.")
                    return

                # Build order list message
                msg_lines = [f"Please choose the **Order ID** to **{lowered}** from the list below, or type the number:\n"]
                for o in user_orders:
                    created = o.get('created_at')
                    created_str = created.strftime('%b %d, %Y') if created else 'Unknown date'

                    # Main line with status and date
                    msg_lines.append(f"📦 Order **#{o['order_id']}** — {o.get('status','Unknown')} — {created_str} — Rs.{o.get('total','0')}")

                    # Only show items for Return/Replace
                    if lowered in ("return", "replace"):
                        items_detail = []
                        for it in o.get('items', []):
                            items_detail.append(f" - {it['product__name']} (Qty: {it['quantity']})")
                        msg_lines.extend(items_detail)

                    msg_lines.append("")

                await self.send_bot("\n".join(msg_lines))

                # Set context to wait for order ID
                self.ctx["flow"] = "awaiting_order_id_input"
                self.ctx["pending_action"] = lowered
                return

        # 7. DEFAULT CHATBOT ENGINE
        reply = await ChatbotEngine.process(self.user, msg)
        if isinstance(reply, dict):
            reply = reply.get("reply", "")

        # Friendly fallback when underlying engine doesn't understand
        if not reply:
            reply = (
                "Hmm, I can only assist with:\n"
                "**return**, **replace**, **cancel**, **track**, or connecting you to an **agent** via chat.\n\n"
                "Please type one of these to continue. 👍"
            )

        await self.send_bot(reply)

        # 8. Save final context state
        self.scope['session']['chat_context'] = self.ctx

    # --- Channel Layer Handlers (Admin Communication) ---

    async def customer_status_check(self, event):
        if self.ctx.get("flow") != "agent_wait":
            return

        username = getattr(self.user, "username", "Guest")
        position = AdminQueue.add(self.session_id, username)
        status_message = f"An admin checked your status: You are currently **#{position}** in the queue. Please continue to wait."
        await self.send_bot(status_message)
        return

    async def admin_connected(self, event):
        admin_id = event.get("from_admin_id")
        self.ctx["flow"] = "agent_connected"
        self.ctx["agent_id"] = admin_id
        await self.send_bot(event.get("message"))

    async def admin_session_ended(self, event):
        self.ctx["flow"] = "bot_active"
        await self.update_conversation_status(self.session_id, 'closed')
        await self.send_bot(event.get("message") or "This chat session has been closed by the agent.")

    async def user_message_proxy(self, event):
        message = event.get("message")
        sender = event.get("from_admin")
        await self.send(text_data=json.dumps({
            "type": "message",
            "sender": "admin",
            "message": message,
            "admin_name": sender
        }))
        
        

## 🧑‍💻 Admin Consumer (No changes needed here)

class AdminChatConsumer(AsyncWebsocketConsumer):

    # --- Database Helper ---
    @database_sync_to_async
    def update_conversation_status(self, session_id, status, agent):
        UniConversation.objects.filter(session_id=session_id).update(
            status=status,
            agent=agent,
            last_active=timezone.now()
        )

    # --- Consumer Lifecycle ---
    async def connect(self):
        self.user = self.scope.get("user")
        self.admin_room_name = f"admin_chat_{self.user.id}"

        await self.channel_layer.group_add("admin_queue", self.channel_name)
        await self.channel_layer.group_add(self.admin_room_name, self.channel_name)

        await self.accept()

        await self.send(text_data=json.dumps({
            "type": "queue_snapshot",
            "payload": AdminQueue.list()
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_name, self.channel_name)
        await self.channel_layer.group_discard(self.admin_room_name, self.channel_name)

    # --- Message Handler ---
    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data)
        except Exception:
            return

        action = data.get("action")
        session_id = data.get("session_id")

        # Admin ending chat
        if action == "end_session":
            await self.update_conversation_status(session_id, 'closed', self.user)
            AdminQueue.remove(session_id)

            await self.channel_layer.group_send(
                f"chat_{session_id}",
                {
                    "type": "admin.session_ended",
                    "message": f"🔴 Admin {self.user.username} has ended the session. Thank you for contacting us.",
                    "session_id": session_id
                }
            )

            await self.channel_layer.group_send(
                "admin_queue",
                {"type": "queue_update", "queue": AdminQueue.list()}
            )

            await self.send(text_data=json.dumps({
                "type": "admin.session_closed",
                "session_id": session_id,
                "message": "Session marked as closed successfully."
            }))
            return

        if action == "check_status":
            if session_id:
                await self.channel_layer.group_send(
                    f"chat_{session_id}",
                    {
                        "type": "customer.status_check"
                    }
                )
            return

        # Admin accepting chat
        if action == "accept_chat":
            admin_id = self.user.id
            admin_username = self.user.username

            await self.update_conversation_status(session_id, 'agent_connected', self.user)

            AdminQueue.remove(session_id)

            await self.channel_layer.group_send(
                "admin_queue",
                {"type": "queue_update", "queue": AdminQueue.list()}
            )

            await self.channel_layer.group_send(
                f"chat_{session_id}",
                {
                    "type": "admin.connected",
                    "from_admin_id": admin_id,
                    "message": f"🟢 Admin {admin_username} has joined the chat. How can I help you?",
                    "session_id": session_id
                }
            )

            await self.send(text_data=json.dumps({
                "type": "admin.accepted",
                "admin_id": admin_id,
                "session_id": session_id
            }))
            return

        # Admin sending chat message to a target user
        if action == "message" and session_id:
            msg = data.get("message")

            convo = await database_sync_to_async(get_object_or_404)(
                UniConversation, session_id=session_id
            )
            # Save agent message to the database
            await database_sync_to_async(convo.messages.create)(
                sender_type='agent',
                content=msg,
                timestamp=timezone.now()
            )

            await self.channel_layer.group_send(
                f"chat_{session_id}",
                {
                    "type": "user.message_proxy",
                    "from_admin": self.user.username,
                    "message": msg
                }
            )

            await self.channel_layer.group_send(
                f"admin_chat_{self.user.id}",
                {
                    "type": "admin.message_echo",
                    "sender": "admin",
                    "message": msg,
                    "admin_name": self.user.username
                }
            )
            return

    # --- Channel Layer Handlers ---
    async def queue_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "queue_snapshot",
            "payload": event.get("queue", [])
        }))

    async def user_message_proxy(self, event):
        await self.send(text_data=json.dumps({
            "type": "message",
            "sender": "user",
            "message": event.get("message"),
            "username": event.get("username")
        }))

    async def admin_message_echo(self, event):
        await self.send(text_data=json.dumps({
            "type": "message",
            "sender": "admin",
            "message": event.get("message"),
            "admin_name": event.get("admin_name")
        }))
