import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone
from asgiref.sync import sync_to_async
from .models import UniConversation, UniMessage # Assuming UniMessage is in .models

logger = logging.getLogger(__name__)


# --- Database Helpers ---

@sync_to_async
def get_conversation_details(session_id):
    """
    Fetches conversation details, including status and attempts to infer 
    if it was a call transfer for UI display.
    """
    convo = UniConversation.objects.filter(session_id=session_id).first()
    if not convo:
        return None
    
    # BEST EFFORT GUESS for Call Transfer:
    # This relies on the convention that an IVR flow sets a distinct status or context.
    # We check the current 'status' or a hypothetical 'flow_status' field.
    current_status = getattr(convo, 'status', 'bot_active')
    
    # Adjust this logic based on how your flow consumer marks IVR transfer sessions
    is_call_transfer = False
    
    # Example 1: Checking for a specific status value (e.g., 'agent_wait' is the next state after IVR)
    # If the customer's consumer sets the flow status in the DB:
    if current_status in ('agent_wait', 'agent_connected'):
         # Assuming a history or context field can confirm IVR origin
        flow_status = getattr(convo, 'flow_status', '').upper()
        if 'IVR' in flow_status or 'CALL' in flow_status:
            is_call_transfer = True

    return {
        "status": current_status,
        "is_call_transfer": is_call_transfer,
        "convo": convo
    }


@sync_to_async
def close_conversation(session_id, admin_user):
    """Sets conversation status to closed, updates agent, and timestamps."""
    try:
        convo = UniConversation.objects.get(session_id=session_id)
        # Only close if it's currently open (e.g., not already 'closed' or 'resolved')
        if convo.status not in ('closed', 'resolved'):
            convo.status = 'closed'
            convo.last_active = timezone.now()
            # Assuming UniConversation has an 'agent' FK field
            convo.agent = admin_user if admin_user.is_authenticated else None 
            convo.save(update_fields=['status', 'last_active', 'agent'])
            return True
        return False
    except UniConversation.DoesNotExist:
        return False


class AdminChatConsumer(AsyncWebsocketConsumer):
    """
    Admin-side websocket at: /ws/support/admin/
    ... (Docstring remains the same) ...
    """

    # ... (connect and disconnect methods remain the same) ...

    # ------------------------------
    # Incoming messages from admin UI
    # ------------------------------
    async def receive(self, text_data=None):
        if not text_data:
            return
        try:
            data = json.loads(text_data)
        except Exception:
            return

        action = data.get("action") or data.get("type")
        session_id = data.get("session_id") or data.get("to") or data.get("session")
        message = (data.get("message") or "").strip()
        admin_user = self.scope.get("user")
        admin_name = getattr(admin_user, "username", "admin")
        
        try:
            # ---------------- load_details (NEW ACTION) ----------------
            if action == "load_details" and session_id:
                details = await get_conversation_details(session_id)
                if details:
                    await self.send(json.dumps({
                        "type": "session_details",
                        "session_id": session_id,
                        # Pass the flow status (e.g., 'bot_active', 'agent_connected')
                        "status": details["status"], 
                        # Pass the source flag for UI badge/button visibility
                        "is_call_transfer": details["is_call_transfer"], 
                    }))
                return

            # ---------------- end_session (NEW ACTION) ----------------
            if action == "end_session" and session_id:
                success = await close_conversation(session_id, admin_user)
                
                if success:
                    close_message = f"🔴 Session closed by Admin {admin_name}. Thank you for contacting us."
                    
                    # 1. Notify the customer's room
                    await self.channel_layer.group_send(
                        f"chat_{session_id}",
                        {
                            "type": "admin.session_ended", # This triggers user-side consumer handler
                            "session_id": session_id,
                            "message": close_message
                        }
                    )
                    
                    # 2. Inform the admin client (triggers UI update)
                    await self.send(json.dumps({
                        "type": "admin.session_closed",
                        "session_id": session_id,
                        "message": "Session marked as closed successfully."
                    }))
                else:
                    await self.send(json.dumps({"type": "admin_system", "message": f"Error: Session {session_id} not found or already closed."}))
                
                return


            # ---------------- get_users ----------------
            if action == "get_users":
                # ... (Existing logic remains the same) ...
                qs = await sync_to_async(list)(UniConversation.objects.order_by("-last_active")[:200])
                recent = [{
                    "session_id": s.session_id,
                    "last_active": (s.last_active.isoformat() if s.last_active else None),
                    "username": (s.customer.username if getattr(s, "customer", None) else None)
                } for s in qs]

                await self.send(json.dumps({"type": "user_list", "users": recent}))
                return

            # ---------------- load_messages (history) ----------------
            if action == "load_messages" and session_id:
                # ... (Existing logic remains the same) ...
                convo = await sync_to_async(lambda: UniConversation.objects.filter(session_id=session_id).first())()
                if not convo:
                    await self.send(json.dumps({"type": "history", "session_id": session_id, "messages": []}))
                    return

                msgs_qs = await sync_to_async(list)(convo.messages.order_by("created_at")[:1000])
                messages = [{
                    "sender": ("admin" if m.sender_type in ("admin", "agent") else ("bot" if m.sender_type == "bot" else "user")),
                    "message": m.content, 
                    "timestamp": m.created_at.isoformat()
                } for m in msgs_qs]
                await self.send(json.dumps({"type": "history", "session_id": session_id, "messages": messages}))
                return

            # ---------------- join_session (admin wants to subscribe to that room) ----------------
            if action == "join_session" and session_id:
                # ... (Existing logic remains the same) ...
                if self.room_name:
                    await self.channel_layer.group_discard(self.room_name, self.channel_name)

                self.room_name = f"chat_{session_id}"
                await self.channel_layer.group_add(self.room_name, self.channel_name) 
                await self.send(json.dumps({"type": "admin_system", "message": f"Joined session {session_id}", "session_id": session_id}))
                return

            # ---------------- agent actions (respond to user agent request) ----------------
            if action in ("allow", "decline", "wait") and session_id:
                # ... (Existing logic remains the same) ...
                reply_text = (
                    "🟢 Agent connected with you." if action == "allow" else
                    "⏳ Please wait, agent will join soon…" if action == "wait" else
                    "❌ All agents are busy right now. Try again later."
                )
                
                if self.channel_layer:
                    await self.channel_layer.group_send(
                        f"chat_{session_id}",
                        {
                            "type": "user.message_proxy", 
                            "from_admin": admin_name,
                            "admin": True,
                            "message": reply_text,
                        }
                    )
                
                if action == "allow":
                    if self.room_name:
                         await self.channel_layer.group_discard(self.room_name, self.channel_name)
                    self.room_name = f"chat_{session_id}"
                    await self.channel_layer.group_add(self.room_name, self.channel_name)
                    await self.send(json.dumps({"type": "admin.accepted", "session_id": session_id})) # Added admin.accepted event for UI status update
                    await self.send(json.dumps({"type": "admin_system", "message": f"Connected to user {session_id}", "session_id": session_id}))
                else:
                    await self.send(json.dumps({"type": "admin_system", "message": f"Action '{action}' sent to user", "session_id": session_id}))
                return

            # ---------------- message (admin -> user) ----------------
            if action == "message" and session_id and message:
                # ... (Existing message logic remains the same) ...
                # 1. Send message to the user room
                if self.channel_layer:
                    await self.channel_layer.group_send(
                        f"chat_{session_id}",
                        {
                            "type": "user.message_proxy", 
                            "from_admin": admin_name,
                            "message": message,
                            "admin": True,
                            "session_id": session_id
                        }
                    )
                
                # 2. Echo the message back to the Admin's client (Frontend display)
                await self.send(json.dumps({
                    "type": "message",
                    "sender": "admin", 
                    "message": message,
                    "session_id": session_id,
                    "timestamp": timezone.now().isoformat()
                }))
                
                # 3. Persist
                try:
                    convo = await sync_to_async(lambda: UniConversation.objects.filter(session_id=session_id).first())()
                    if convo:
                        await sync_to_async(UniMessage.objects.create)(
                            conversation=convo,
                            sender_type="agent", 
                            content=message 
                        )
                        convo.last_active = timezone.now()
                        await sync_to_async(convo.save)(update_fields=["last_active"])
                except Exception:
                    logger.exception("Failed saving admin message")
                    
                # 4. Acknowledge
                await self.send(json.dumps({"type": "admin_ack", "to": session_id, "message": "sent"}))
                return

            # ---------------- broadcast (admin -> all users) ----------------
            if action == "broadcast" and message:
                # ... (Existing logic remains the same) ...
                q = await sync_to_async(list)(UniConversation.objects.order_by("-last_active")[:200])
                for s in q:
                    if self.channel_layer:
                        await self.channel_layer.group_send(
                            f"chat_{s.session_id}",
                            {
                                "type": "user.message_proxy", 
                                "from_admin": admin_name,
                                "message": message,
                                "session_id": s.session_id
                            }
                        )
                await self.send(json.dumps({"type": "admin_ack", "message": "broadcast_sent"}))
                return

            # unknown action fallback
            await self.send(json.dumps({"type": "admin_system", "message": "Unknown action"}))
        except Exception:
            logger.exception("Error in admin.receive()")
            await self.send(json.dumps({"type": "admin_system", "message": "⚠️ Internal error"}))


    # ------------------------------
    # Forward customer/group events to this admin client
    # ------------------------------
    
    # FIX: Handler for messages coming FROM the Customer (via SupportChatConsumer)
    async def user_message_proxy(self, event):
        """Handler for messages sent by the user/customer."""
        # ... (Existing logic remains the same) ...
        payload = {
            "type": "message",
            "sender": "user",
            "session_id": event.get("session_id"),
            "username": event.get("username") or "Guest",
            "message": event.get("message"),
            "timestamp": timezone.now().isoformat(),
        }
        try:
            await self.send(json.dumps(payload))
        except Exception:
            logger.exception("user_message_proxy send failed")

    # NOTE: The original 'proxy_message' handler is generic. We can keep it or remove it.
    async def proxy_message(self, event):
        # ... (Existing logic remains the same) ...
        sender_type = "user" if event.get("from_user") else "admin" if event.get("from_admin") else "system"
        payload = {
            "type": "message",
            "sender": sender_type, 
            "message": event.get("message"),
            "timestamp": timezone.now().isoformat(),
        }
        try:
            await self.send(json.dumps(payload))
        except Exception:
            logger.exception("proxy_message send failed")

    # user typed agent -> forwarded to admins
    async def agent_request(self, event):
        """Handler for 'ring' event when a user requests an agent."""
        # ... (Existing logic remains the same) ...
        try:
            await self.send(json.dumps({
                "type": "ring",
                "session_id": event.get("session_id"),
                "username": event.get("username"),
                "message": "🔔 User requests an agent",
                "timestamp": timezone.now().isoformat()
            }))
        except Exception:
            logger.exception("agent_request failed")

    # NOTE: You may also need a handler for 'conversation.bot_reply' 
    async def conversation_bot_reply(self, event):
        """Handler for when a bot replies in a conversation."""
        # ... (Existing logic remains the same) ...
        session_id = event.get("session_id")
        
        await self.send(json.dumps({
            "type": "conversation.bot_reply_notification",
            "session_id": session_id,
            "message": "Chatbot replied to conversation."
        }))

    # 🟢 NEW HANDLER: Notifies the admin client that the user's session was ended by another admin 🟢
    async def admin_session_ended(self, event):
        """Handler for when another agent closes a customer's session (receives via channel layer group send)."""
        payload = {
            "type": "admin.session_closed",
            "session_id": event.get("session_id"),
            "message": event.get("message") or "The session has been ended by another agent."
        }
        try:
            # Send the custom closing event to the admin's currently connected consumer
            await self.send(json.dumps(payload))
        except Exception:
            logger.exception("admin_session_ended send failed")