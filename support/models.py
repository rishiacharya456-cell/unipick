from django.conf import settings
from django.db import models
from django.utils import timezone
from decimal import Decimal

# Correct imports from shop app
from shop.models import Order, OrderItem, Wallet

User = settings.AUTH_USER_MODEL


# ======================================================
# 📚 HELP CENTRE MODELS
# ======================================================

class HelpCategory(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class HelpArticle(models.Model):
    category = models.ForeignKey(
        HelpCategory,
        on_delete=models.CASCADE,
        related_name="articles"
    )
    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    content = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title


# ======================================================
# 🎫 SUPPORT TICKET SYSTEM
# ======================================================

class SupportTicket(models.Model):
    CATEGORY_CHOICES = [
        ("Order Issue", "Order Issue"),
        ("Payment", "Payment"),
        ("Product", "Product"),
        ("Other", "Other"),
    ]

    PRIORITY_CHOICES = [
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
    ]

    STATUS_CHOICES = [
        ("Open", "Open"),
        ("In Progress", "In Progress"),
        ("Resolved", "Resolved"),
        ("Closed", "Closed"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="support_tickets")
    subject = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="Low")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Open")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Ticket #{self.id} - {self.subject}"


class TicketMessage(models.Model):
    ticket = models.ForeignKey(
        SupportTicket,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="support_messages"
    )
    message = models.TextField()
    attachment = models.FileField(upload_to="support_attachments/", blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Message from {self.sender} on Ticket #{self.ticket.id}"

from django.db import models
from django.conf import settings
from django.utils import timezone # Import timezone for completeness

# Use custom user model
User = settings.AUTH_USER_MODEL

class UniConversation(models.Model):
    # 1. Customer Field (The user who started the chat)
    customer = models.ForeignKey( # This field is correctly named 'customer'
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uni_conversations"
    )

    session_id = models.CharField(max_length=100, unique=True)
    
    # 2. CRITICAL FIX: Adding the missing timestamp fields
    created = models.DateTimeField(auto_now_add=True) # <-- This is the field 'created'
    last_active = models.DateTimeField(auto_now=True) # <-- This is the 'last_active' field
    
    is_active = models.BooleanField(default=True)
    needs_agent = models.BooleanField(default=False)
    
    STATUS_CHOICES = [
        ("bot_active", "Bot Active"),
        ("waiting", "Waiting for Agent"),
        ("agent_connected", "Agent Connected"),
        ("closed", "Closed"),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="bot_active") 
    
    # 3. Agent Field (for the staff member who accepted the chat)
    agent = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name="accepted_conversations"
    )

    def __str__(self):
        # Added customer check for a better string representation
        cust_str = self.customer.username if self.customer else "Guest"
        return f"Conversation {self.id} - {cust_str} - {self.session_id}"
# NOTE: You MUST run makemigrations and migrate after adding the 'customer' field.

# support/models.py

class UniMessage(models.Model):
    SENDER_TYPES = (
        ("user", "User"),
        ("bot", "Bot"),
        ("agent", "Agent"),
        ("system", "System"),
    )

    MESSAGE_TYPES = (
        ("text", "Text"),
        ("image", "Image"),
        ("system", "System"),
    )

    conversation = models.ForeignKey(
        UniConversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    sender_type = models.CharField(max_length=20, choices=SENDER_TYPES)
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default="text")

    # Normal text message
    content = models.TextField(null=True, blank=True)

    # Image message
    image = models.ImageField(upload_to="chat_images/", null=True, blank=True)

    # ----------------------------
    # 🔥 CRITICAL FIELDS ADDED
    # ----------------------------

    # When user clicks "Talk to human"
    agent_request = models.BooleanField(default=False)

    # When admin accepts
    agent_connected = models.BooleanField(default=False)

    # When admin rejects / timeout
    agent_declined = models.BooleanField(default=False)

    # Useful for showing message read status
    is_read = models.BooleanField(default=False)

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message {self.id} in {self.conversation.session_id}"



# ======================================================
# 🔄 RETURN REQUESTS
# ======================================================

class ReturnRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, null=True, blank=True)

    product_name = models.CharField(max_length=255, null=True, blank=True)
    refund_method = models.CharField(max_length=50, null=True, blank=True)

    reason = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"ReturnRequest #{self.id} - Order {self.order.id}"


class OrderReturn(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="support_returns")
    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, null=True, blank=True)

    reason = models.TextField()
    refund_method = models.CharField(max_length=50)

    bank_account_name = models.CharField(max_length=255, blank=True, null=True)
    account_number = models.CharField(max_length=50, blank=True, null=True)
    ifsc_code = models.CharField(max_length=20, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Return #{self.id} for Order {self.order.id}"


# ======================================================
# 📦 ORDER CANCEL / REFUND
# ======================================================

class OrderCancellation(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
        ("Refunded", "Refunded"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="order_cancellations")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="support_cancellations")
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def process_refund(self):
        if self.status == "Approved":
            wallet, _ = Wallet.objects.get_or_create(user=self.user)
            wallet.balance += Decimal(self.order.total_price)
            wallet.save()
            self.status = "Refunded"
            self.save()

    def __str__(self):
        return f"Cancellation #{self.id} - {self.status}"


class LiveAgentQueue(models.Model):
    """
    A user enters this queue when they type:
    -> 'agent'
    -> 'connect to agent'
    -> 'live agent'
    etc.

    Admin panel will show:
    - username
    - session_id
    - waiting time
    - status = waiting / accepted / declined / hold / done
    """

    STATUS_CHOICES = [
        ("waiting", "Waiting"),
        ("accepted", "Accepted"),
        ("declined", "Declined"),
        ("hold", "Hold"),
        ("completed", "Completed"),
    ]

    session_id = models.CharField(max_length=100)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="live_agent_requests",
        null=True,
        blank=True
    )

    username = models.CharField(max_length=120, blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="waiting")

    requested_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.username or 'Guest'} - {self.status}"



# ========= Conversation Feedback / Rating ==========
class ConversationFeedback(models.Model):
    conversation = models.OneToOneField(
        UniConversation,
        on_delete=models.CASCADE,
        related_name="feedback"
    )
    rating = models.PositiveIntegerField()  # 1 to 5 rating
    comment = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback for Conversation {self.conversation.id} - {self.rating}⭐"


class BotFeedback(models.Model):
    conversation = models.OneToOneField(
        UniConversation,
        on_delete=models.CASCADE,
        related_name="bot_feedback"
    )
    rating = models.PositiveIntegerField()  # 1 to 5
    comment = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bot Feedback for Conversation {self.conversation.id} - {self.rating}⭐"
    
    
    
class CustomerHelpline(models.Model):
    class Meta:
        verbose_name = "Customer Helpline"
        verbose_name_plural = "Customer Helpline"

    def __str__(self):
        return "Customer Helpline"

