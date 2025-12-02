from django.urls import path
from . import views

app_name = "Derma"

urlpatterns = [
    path("questionnaire/", views.questionnaire, name="questionnaire"),

    # NEW SCAN FLOW
    path("scan/", views.scan_page, name="scan"),
    path("qr/<str:session_id>/", views.qr_code, name="qr_code"),
    path("mobile_scan/<str:session_id>/", views.mobile_scan_page, name="mobile_scan"),
    path("mobile_upload/<str:session_id>/", views.mobile_upload, name="mobile_upload"),
    path("upload_capture/", views.upload_capture, name="upload_capture"),
    path("check_scan/", views.check_scan, name="check_scan"),
    path("analyze/", views.analyze_now, name="analyze_now"),
    path("result/", views.result_page, name="result"),

    # OLD UPLOAD SCAN (backup)
    path("upload_scan/", views.upload_scan, name="upload_scan"),
]
