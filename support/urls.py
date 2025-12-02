from django.urls import path
from . import views

app_name = 'support'

urlpatterns = [
    # --- Help Centre ---
    path('help_centre/', views.help_centre, name='help_centre'),
    path('article/<slug:slug>/', views.article_detail, name='article_detail'),
    path('search/', views.search_help, name='search_help'),

    # --- Ticket System ---
    path('tickets/', views.ticket_list, name='ticket_list'),
    path('tickets/new/', views.ticket_create, name='ticket_create'),
    path('tickets/<int:pk>/', views.ticket_detail, name='ticket_detail'),
    path('tickets/<int:pk>/message/', views.ticket_add_message, name='ticket_add_message'),


    # --- UNIPICK Chat (Admin) ---
    
    # Admin chat list
    path('admin/chat/', views.admin_chat_list, name='admin_chat_list'),

    # CORRECTED: UUID Path for Admin Chat Detail (Removes the 'support/' prefix)
    path('admin/chat/<uuid:session_id>/', views.admin_chat_detail, name='admin_chat_detail'),
    
    # CORRECTED: UUID Path for Sending Message (Removes the 'support/' prefix)
    path('admin/chat/<uuid:session_id>/send/', views.admin_send_message, name='admin_send_message'),
    
    
    path("fetch-messages/", views.fetch_messages, name="fetch_messages"),
    path("admin/queue/", views.admin_queue, name="admin_queue"),
]