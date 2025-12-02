# support/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse, HttpResponseForbidden
from django.db.models import Q
from django.utils.crypto import get_random_string
from django.utils import timezone

from .models import (
    HelpCategory, HelpArticle,
    SupportTicket, TicketMessage,
    UniConversation, UniMessage,
)
from .forms import TicketCreateForm, TicketMessageForm


# ======================================================
# 📘 HELP CENTRE
# ======================================================

def help_centre(request):
    categories = HelpCategory.objects.all()
    featured_articles = HelpArticle.objects.order_by('-created_at')[:5]
    return render(request, "support/help_centre.html", {
        "categories": categories,
        "featured_articles": featured_articles,
    })


def article_detail(request, slug):
    article = get_object_or_404(HelpArticle, slug=slug)
    steps = []

    if ":-" in article.content:
        parts = [p.strip() for p in article.content.split(":-") if p.strip()]
        steps = parts[1:] if len(parts) > 1 else parts

    return render(request, "support/article_detail.html", {
        "article": article,
        "steps": steps,
    })


def search_help(request):
    q = request.GET.get('q', '')
    results = HelpArticle.objects.filter(title__icontains=q) if q else []
    return render(request, "support/search_results.html", {
        "query": q,
        "results": results,
    })


# ======================================================
# 🎟 SUPPORT TICKET SYSTEM
# ======================================================

@login_required
def ticket_list(request):
    tickets = SupportTicket.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "support/ticket_list.html", {"tickets": tickets})


@login_required
def ticket_create(request):
    if request.method == "POST":
        form = TicketCreateForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.user = request.user
            ticket.save()

            TicketMessage.objects.create(
                ticket=ticket,
                sender=request.user,
                message=ticket.description,
            )

            return redirect("support:ticket_detail", pk=ticket.pk)
    else:
        form = TicketCreateForm()

    return render(request, "support/ticket_form.html", {"form": form})


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(SupportTicket, pk=pk)

    if ticket.user != request.user and not request.user.is_staff:
        return HttpResponseForbidden()

    form = TicketMessageForm()
    messages = ticket.messages.select_related('sender').all()

    return render(request, "support/ticket_detail.html", {
        "ticket": ticket,
        "messages": messages,
        "form": form,
    })


@login_required
def ticket_add_message(request, pk):
    ticket = get_object_or_404(SupportTicket, pk=pk)

    if ticket.user != request.user and not request.user.is_staff:
        return HttpResponseForbidden()

    if request.method == "POST":
        form = TicketMessageForm(request.POST, request.FILES)

        if form.is_valid():
            msg = form.save(commit=False)
            msg.ticket = ticket
            msg.sender = request.user
            msg.save()

            ticket.updated_at = msg.created_at
            ticket.save(update_fields=["updated_at"])

            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"ok": True})

            return redirect("support:ticket_detail", pk=pk)

        else:
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"ok": False, "errors": form.errors}, status=400)

    return redirect("support:ticket_detail", pk=pk)


# ======================================================
# 💬 UNIPICK CHAT SYSTEM
# ======================================================

# ------------------------------
# 1️⃣ Customer Chat Entry
# ------------------------------
@login_required
def customer_chat(request):
    convo, created = UniConversation.objects.get_or_create(
        user=request.user,
        defaults={
            "session_id": get_random_string(24),
            "last_active": timezone.now()
        }
    )

    messages = convo.messages.order_by("timestamp")

    return render(request, "support/customer_chat.html", {
        "conversation": convo,
        "messages": messages,
    })


@login_required
def customer_send_message(request):
    if request.method == "POST":
        convo_id = request.POST.get("conversation_id")
        text_msg = request.POST.get("message", "").strip()

        convo = get_object_or_404(UniConversation, id=convo_id)

        if text_msg:
            UniMessage.objects.create(
                conversation=convo,
                sender_type="user",
                message_type="text",
                content=text_msg,
            )

            convo.last_active = timezone.now()
            convo.save(update_fields=["last_active"])

        return JsonResponse({"ok": True})

    return JsonResponse({"ok": False}, status=400)


# ======================================================
# 👩‍💼 ADMIN – ALL CHATS LIST
# ======================================================

@staff_member_required
def admin_chat_list(request):
    sessions = UniConversation.objects.order_by("-last_active")
    return render(request, "support/admin_list.html", {"sessions": sessions})


# ======================================================
# 👩‍💼 ADMIN – SPECIFIC CHAT WINDOW
# ======================================================
from django.shortcuts import render, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
# Assuming UniConversation is imported correctly

@staff_member_required
# CHANGE the parameter name from convo_id to session_id
def admin_chat_detail(request, session_id): 
    
    # 1. Use the session_id (UUID) to fetch the conversation object
    #    You need to look up by the session_id field, not the primary key (id).
    convo = get_object_or_404(UniConversation, session_id=session_id)
    
    # 2. Fetch messages
    messages = convo.messages.order_by("timestamp")

    return render(request, "support/admin_chat_detail.html", {
        "conversation": convo,
        "messages": messages,
        # This value is correct for the template:
        "session_id": convo.session_id, 
    })


# ======================================================
# 👩‍💼 ADMIN – SEND MESSAGE
# ======================================================
@staff_member_required
def admin_send_message(request, convo_id):
    if request.method == "POST":
        convo = get_object_or_404(UniConversation, id=convo_id)
        msg = request.POST.get("message", "").strip()

        if msg:
            UniMessage.objects.create(
                conversation=convo,
                sender_type="agent",
                message_type="text",
                content=msg,
            )

            convo.last_active = timezone.now()
            convo.save(update_fields=["last_active"])

        return JsonResponse({"ok": True})

    return JsonResponse({"ok": False}, status=400)


# ======================================================
# 👥 ADMIN – LIVE QUEUE PAGE
# ======================================================
@staff_member_required
def admin_queue(request):
    return render(request, "support/admin_queue.html")


# ======================================================
# 🔄 AJAX – FETCH MESSAGES (Customer Side Polling)
# ======================================================
def fetch_messages(request):
    session_id = request.session.get("chat_session_id")

    convo = UniConversation.objects.filter(session_id=session_id).first()

    if not convo:
        return JsonResponse({"messages": []})

    msgs = convo.messages.order_by("timestamp")

    return JsonResponse({
        "messages": [
            {
                "sender": m.sender_type,
                "type": m.message_type,
                "content": m.content,
                "image": m.image.url if m.image else None,
                "time": m.timestamp.strftime("%H:%M"),
            }
            for m in msgs
        ]
    })
