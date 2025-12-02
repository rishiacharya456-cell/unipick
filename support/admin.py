from django.contrib import admin
from .models import (
    SupportTicket,
    OrderCancellation,
    TicketMessage,
    HelpCategory,
    HelpArticle,
    UniConversation,
    UniMessage,
    ReturnRequest,
    OrderReturn
)
from .models import UniConversation
from django.contrib import admin
# --------------------------
# UniPick Chat

# support/admin.py
# support/admin.py
from django.contrib import admin
# Ensure UniConversation and UniMessage are imported
from .models import UniConversation, UniMessage

@admin.register(UniConversation)
class UniConversationAdmin(admin.ModelAdmin):
    # FIX 1: Using 'created' as the most likely correct field name for the timestamp
    list_display = ('session_id', 'display_customer_username', 'created', 'status', 'agent')
    
    # FIX 2: Using 'created' in list_filter to match the model field
    list_filter = ('status', 'agent', 'created') 
    
    # The custom method correctly references 'customer' (the ForeignKey field)
    def display_customer_username(self, obj):
        # We rely on the ForeignKey field being named 'customer'
        if obj.customer:
            return obj.customer.username 
        return "Guest"
    
    display_customer_username.short_description = 'Customer'
    # The order field correctly references 'customer'
    display_customer_username.admin_order_field = 'customer' 
    search_fields = ('session_id', 'customer__username')


@admin.register(UniMessage)
class UniMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "sender_type", "message_type", "timestamp")
    search_fields = ("conversation__session_id", "content")
    list_filter = ("sender_type", "message_type", "timestamp")


# --------------------------
# Support Tickets
# --------------------------
@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'subject', 'status', 'priority', 'created_at')
    search_fields = ('subject', 'user__username', 'status')


# --------------------------
# Order Cancellations
# --------------------------
@admin.register(OrderCancellation)
class OrderCancellationAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'user', 'reason', 'status', 'created_at')
    search_fields = ('order__id', 'user__username')


# --------------------------
# Ticket Messages
# --------------------------
@admin.register(TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'ticket', 'sender', 'created_at')
    search_fields = ('ticket__subject', 'sender__username')


# --------------------------
# Help Categories / Articles
# --------------------------
@admin.register(HelpCategory)
class HelpCategoryAdmin(admin.ModelAdmin):
    list_display = [f.name for f in HelpCategory._meta.fields]
    search_fields = [f.name for f in HelpCategory._meta.fields]


@admin.register(HelpArticle)
class HelpArticleAdmin(admin.ModelAdmin):
    list_display = [f.name for f in HelpArticle._meta.fields]
    search_fields = [f.name for f in HelpArticle._meta.fields]




# --------------------------
# Return Requests
# --------------------------
@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'order', 'order_item', 'refund_method', 'created_at')
    search_fields = ('user__username', 'order__id')


@admin.register(OrderReturn)
class OrderReturnAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'order', 'order_item', 'refund_method',
        'bank_account_name', 'account_number', 'ifsc_code', 'created_at'
    )
    search_fields = ('order__id', 'order_item__id')



from django.contrib import admin
from .models import UniConversation, ConversationFeedback, BotFeedback


@admin.register(ConversationFeedback)
class ConversationFeedbackAdmin(admin.ModelAdmin):
    list_display = ("conversation", "rating", "submitted_at")
    list_filter = ("rating", "submitted_at")
    search_fields = ("conversation__id", "comment")


@admin.register(BotFeedback)
class BotFeedbackAdmin(admin.ModelAdmin):
    list_display = ("conversation", "rating", "submitted_at")
    list_filter = ("rating", "submitted_at")
    search_fields = ("conversation__id", "comment")



from django.contrib import admin
from django.template.response import TemplateResponse
from .models import CustomerHelpline

@admin.register(CustomerHelpline)
class CustomerHelplineAdmin(admin.ModelAdmin):
    change_list_template = "support/admin_queue.html"

    def changelist_view(self, request, extra_context=None):
        context = {"title": "Customer Helpline Queue"}
        return TemplateResponse(request, "support/admin_queue.html", context)
