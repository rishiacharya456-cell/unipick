import json
import threading
from channels.generic.websocket import AsyncWebsocketConsumer

# ============================================================
#               IN-MEMORY ADMIN QUEUE
# ============================================================

class AdminQueue:
    """
    Thread-safe in-memory admin queue.
    Stores list of dictionaries: [{"session_id": "...", "username": "...", "status": "waiting", "source": "chat|call"}]
    """
    _lock = threading.Lock()
    _queue = [] 

    @classmethod
    def add(cls, session_id: str, username: str, source: str = 'chat') -> int:
        """
        Add user to queue if not already present, identified by session_id.
        Source indicates if it is a 'chat' (default) or 'call').
        Returns their 1-based position.
        """
        with cls._lock:
            # Check if session ID is already in the queue
            try:
                # Find current index (position) if already queued
                index = next(i for i, item in enumerate(cls._queue) if item["session_id"] == session_id)
                
                # If session exists, update source and username
                cls._queue[index]["source"] = source
                cls._queue[index]["username"] = username

                # Position is 1-based
                return index + 1 
            except StopIteration:
                # User is NOT queued, so add them
                user_data = {
                    "session_id": session_id,
                    "username": username,
                    "status": "waiting",
                    "source": source.lower() 
                }
                cls._queue.append(user_data)
                
                # Position is the new length
                return len(cls._queue)

    @classmethod
    def remove(cls, session_id: str):
        """Remove user from queue based on session_id."""
        with cls._lock:
            # Recreate the list, excluding the session_id to be removed
            cls._queue = [item for item in cls._queue if item["session_id"] != session_id]

    @classmethod
    def list(cls):
        """
        Return full queue snapshot.
        Adds 'is_call' and 'display_status' flags for frontend consumption.
        """
        with cls._lock:
            snapshot = cls._queue.copy()
            
        # Process the queue items for the frontend
        processed_queue = []
        for item in snapshot:
            is_call = item.get("source", 'chat').lower() == 'call'
            display_status = "Call Wait" if is_call else "Chat Wait"
            
            processed_queue.append({
                "session_id": item["session_id"],
                "customer_name": item["username"], # Rename key for clarity in frontend
                "source": item.get("source", 'chat'),
                "is_call": is_call,
                "display_status": display_status,
                "status": item["status"] # 'waiting'
            })
            
        return processed_queue

    @classmethod
    def clear(cls):
        """Clear the queue completely."""
        with cls._lock:
            cls._queue.clear()

# ============================================================
#               ADMIN QUEUE CONSUMER
# ============================================================

class AdminQueueConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        # Join WebSocket group for admin queue updates
        await self.channel_layer.group_add("admin_queue", self.channel_name)
        await self.accept()

        # Send full queue snapshot
        await self.send_queue_update()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("admin_queue", self.channel_name)

    # --------------------------------------------------------
    # Channel Layer Handlers
    # --------------------------------------------------------
    
    async def queue_update(self, event):
        """Receives queue updates and sends them to the connected admin."""
        await self.send(text_data=json.dumps({
            "type": "queue.update",
            "queue": event["queue"]
        }))

    async def call_incoming_alert(self, event):
        """Sends an immediate ring/alert to the agent's queue dashboard for new calls."""
        await self.send(text_data=json.dumps({
            "type": "call.incoming_alert",
            "session_id": event.get("session_id"),
            "customer_name": event.get("customer_name"),
            "is_call": True 
        }))
        
    # --------------------------------------------------------
    # Internal Methods
    # --------------------------------------------------------
    
    async def send_queue_update(self):
        """Fetches the latest queue state and sends it to the current user."""
        queue = AdminQueue.list()
        await self.send(text_data=json.dumps({
            "type": "queue.update",
            "queue": queue
        }))

    async def receive(self, text_data):
        """Handles incoming messages from the admin (e.g., manual queue refresh)."""
        data = json.loads(text_data)
        action = data.get('action')

        if action == 'request_queue_refresh':
            await self.send_queue_update()