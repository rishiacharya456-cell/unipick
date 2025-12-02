from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from shop import views_auth, views_totp
from shop.views import (
    get_admin_notifications, get_admin_stats, get_rider_stats,
    get_low_stock, get_cancel_reasons, get_refund_stats,
    get_issue_stats, daily_summary_json, period_summary_json,
    export_summary_excel, export_month_excel
)

urlpatterns = [

    # ----------------------------------------
    # 🔐 Custom Admin Authentication
    # ----------------------------------------
    path('admin/login/', views_auth.custom_admin_login, name='custom_admin_login'),
    path('admin/totp-enroll/', views_totp.totp_enroll, name='admin_totp_enroll'),

    # Admin Stats APIs
    path("get_admin_notifications/", get_admin_notifications),
    path("get_admin_stats/", get_admin_stats),
    path("get_rider_stats/", get_rider_stats),
    path("get_low_stock/", get_low_stock),
    path("get_cancel_reasons/", get_cancel_reasons),
    path("get_refund_stats/", get_refund_stats),
    path("get_issue_stats/", get_issue_stats),
    path("api/daily-summary/", daily_summary_json, name="daily_summary_json"),
    path("api/period-summary/", period_summary_json, name="period_summary_json"),
    path("api/export-summary-excel/", export_summary_excel, name="export_summary_excel"),
    path("api/export-month-excel/", export_month_excel, name="export_month_excel"),

    # ----------------------------------------
    # 🏛️ Default Django Admin
    # ----------------------------------------
    path('admin/', admin.site.urls),

    # ----------------------------------------
    # 🔐 Two-Factor Authentication (ADMIN ONLY)
    # ----------------------------------------
    path("2fa/", include("two_factor.urls")),

    # ----------------------------------------
    # 🛍️ Customer-facing App URLs
    # ----------------------------------------
    path('', include('shop.urls')),
    path('support/', include(('support.urls', 'support'), namespace='support')),
    path('Derma/', include(('Derma.urls', 'Derma'), namespace='Derma')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
