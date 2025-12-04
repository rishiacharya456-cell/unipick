import os
import requests
from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Product, Category, Cart, Order, CartItem,OrderItem
from .utils import calculate_shipping_cost, calculate_tax
import json
from decimal import Decimal
import random
from django.core.mail import send_mail
import logging
from .models import Rider  # make sure Rider model exists
import os, uuid, random, json, base64
from datetime import datetime
import datetime
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from datetime import date, datetime
import base64
from django.core.files.base import ContentFile
from django.contrib.auth.hashers import make_password
from django.views.decorators.csrf import csrf_exempt
from .models import Rider, Delivery, Notification
from django.contrib.auth.hashers import check_password
from django.db.models import Q
from .models import GiftCard






# Set up logger
logger = logging.getLogger(__name__) 


import json
from django.shortcuts import render
from .models import Product, Category, SkinType, ProductType,Ingredient,HairType
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages
from django.http import JsonResponse
from django.core.files.storage import default_storage

# Helper function to fetch products for a given category name
def get_products_by_category(category_name):
    category = get_object_or_404(Category, name=category_name)  # Safely fetch category
    return Product.objects.filter(category=category)

# Login view
def login(request):
    # Don't automatically redirect authenticated users to the index page if they're visiting the login page
    if request.method == "POST":
        phone = request.POST.get('phone')
        password = request.POST.get('password')

        # Authenticate user (you may change the username field if using phone instead of username)
        user = authenticate(request, username=phone, password=password)

        if user is not None:
            auth_login(request, user)  # Log the user in
            return redirect('shop:index')  # Redirect to home page (index) after successful login
        else:
            messages.error(request, "Invalid credentials")  # Show error message on invalid credentials
    
    # Render login page, do not redirect if the user is already logged in
    return render(request, 'shop/login.html')

def rider(request):
    """
    Rider login. Accepts either phone or email (personal_phone, phone, personal_email).
    Template expected at: shop/templates/shop/rider.html
    """

    if request.method == "POST":
        # 1️⃣ Get user input safely
        identifier = (request.POST.get("phone")
                      or request.POST.get("email")
                      or request.POST.get("username")
                      or "").strip()
        password = request.POST.get("password", "").strip()

        # 2️⃣ Validate required fields
        if not identifier or not password:
            messages.error(request, "Please provide phone/email and password.")
            return render(request, "shop/rider.html")

        # 3️⃣ Find the rider by phone or email (ignore case)
        rider = Rider.objects.filter(
            Q(personal_email__iexact=identifier) |
            Q(personal_phone__iexact=identifier) |
            Q(phone__iexact=identifier)
        ).first()

        if not rider:
            messages.error(request, "No rider found with that phone/email.")
            return render(request, "shop/rider.html")

        # 4️⃣ Check password match (support plain & hashed)
        stored_password = rider.password or ""

        if stored_password.startswith("pbkdf2_") or stored_password.startswith("argon2$"):
            # For hashed passwords
            valid = check_password(password, stored_password)
        else:
            # For plain passwords (old accounts)
            valid = password == stored_password

        if valid:
            # 5️⃣ Save session and redirect
            request.session["rider_id"] = rider.id
            request.session["rider_name"] = f"{rider.first_name or ''} {rider.last_name or ''}".strip()
            messages.success(request, f"Welcome, {rider.first_name or 'Rider'}!")

            return redirect("shop:rider_dashboard")  # make sure this URL name exists
        else:
            messages.error(request, "Invalid password.")
            return render(request, "shop/rider.html")

    # GET request → show login form
    return render(request, "shop/rider.html")

from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Order, Rider  # Adjust if models are in another app
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from datetime import date
from .models import Order, Rider, Signup  # make sure Signup is imported

from datetime import date
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from .models import Order, Rider, Signup
from .models import Order, Rider, Signup, Address
from .models import Order, Signup, Address, Rider, RiderNotification


@ensure_csrf_cookie  # ✅ Ensures CSRF cookie is set even if it's not in the request
@csrf_protect        # ✅ Protects POST requests from CSRF
@login_required



def rider_dashboard(request):
    # 🧾 Check login via session
    if "rider_id" not in request.session:
        messages.error(request, "Please log in to access your dashboard.")
        return redirect("rider")

    rider_id = request.session["rider_id"]
    rider = Rider.objects.get(id=rider_id)

    # ✅ Handle Profile Update
    if request.method == "POST" and "update_profile" in request.POST:
        rider.first_name = request.POST.get("full_name", rider.first_name)
        rider.last_name = request.POST.get("last_name", rider.last_name)    
        rider.phone = request.POST.get("phone", rider.phone)
        rider.address = request.POST.get("address", rider.address)
        rider.save()
        messages.success(request, "Profile updated successfully!")
        return redirect("shop:rider_dashboard")

    # 🟢 Active Deliveries (orders not yet delivered or cancelled)
    orders = (
        Order.objects.filter(assigned_rider=rider)
        .exclude(status__in=["Cancelled", "Delivered"])
        .order_by("-created_at")
    )

    deliveries = []
    for order in orders:
        customer = Signup.objects.filter(user=order.user).first()
        customer_name = customer.full_name if customer else order.user.username
        phone = customer.phone if (customer and customer.phone) else getattr(order.user, "phone", "N/A")
        email = customer.email if (customer and customer.email) else getattr(order.user, "email", "N/A")
        saved_address = Address.objects.filter(user=order.user).first()

        address = (
            order.shipping_address
            if order.shipping_address
            else (
                saved_address.address_line
                if saved_address
                else (customer.address if (customer and customer.address) else "N/A")
            )
        )

        total_bill = order.total_price or 0

        deliveries.append({
            "id": order.id,
            "order_id": f"ORD{order.id}",
            "customer_name": customer_name,
            "phone": phone,
            "email": email,
            "address": address,
            "status": order.status,
            "total_bill": total_bill,
            "payment_method": order.get_payment_method_display(),
            "payment_status": "Paid" if order.payment_method != "cod" else "Pending",
            "delivery_date": order.delivery_date,
        })

    # 🟢 Stats
    today_deliveries = Order.objects.filter(
        assigned_rider=rider,
        status="Delivered",
        updated_at__date=date.today()
    ).count()

    total_delivered = Order.objects.filter(
        assigned_rider=rider,
        status="Delivered"
    ).count()

    today_earnings = total_delivered * 50
    pending_orders = len(deliveries)

    # 🟢 Delivery History
    history = Order.objects.filter(
        assigned_rider=rider,
        status="Delivered"
    ).order_by("-updated_at")

    # 🔔 Fetch Real Notifications from DB (no dummy data)
    notifications = RiderNotification.objects.filter(
        rider=rider
    ).order_by('-created_at')[:10]

    # 🏠 Addresses related to orders
    all_addresses = Address.objects.filter(user__in=orders.values_list("user", flat=True))

    # ♻️ Assigned Returns / Replacements — ✅ FIXED field name
    assigned_refunds = Refund.objects.filter(
        assigned_rider=rider
    ).select_related("order", "order__user").order_by("-request_date")

    # 🧩 Context for Template
    context = {
        "rider": rider,
        "deliveries": deliveries,
        "today_deliveries": today_deliveries,
        "today_earnings": f"₹{today_earnings}",
        "pending_orders": pending_orders,
        "history": history,
        "notifications": notifications,
        "all_addresses": all_addresses,
        "assigned_refunds": assigned_refunds,   # ✅ Added refunds list here
    }

    return render(request, "shop/rider_dashboard.html", context)





from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.http import JsonResponse

@csrf_exempt
def delivery_failed(request, order_id):
    """When rider marks a delivery as failed."""
    from .models import Order, RiderNotification

    if request.method == "POST":
        try:
            order = Order.objects.get(id=order_id)
            rider = order.assigned_rider

            if not rider:
                return JsonResponse({"error": "No rider assigned"}, status=400)

            # Increment delivery attempts
            order.delivery_attempts += 1

            # Cancel after 3 failed attempts
            if order.delivery_attempts >= 3:
                order.status = "Cancelled"
                msg = f"❌ Order #{order.id} cancelled after 3 failed delivery attempts."
            else:
                msg = f"⚠️ Delivery attempt {order.delivery_attempts} failed for Order #{order.id}. Please retry."

            order.save()

            # Save in DB and send WebSocket notification
            RiderNotification.objects.create(rider=rider, message=msg)
            try:
                from .utils import notify_rider
                notify_rider(rider.id, msg)
            except Exception as e:
                print(f"❌ WebSocket send error for delivery failed: {e}")

            return JsonResponse({"message": msg})

        except Order.DoesNotExist:
            return JsonResponse({"error": "Order not found"}, status=404)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request"}, status=400)






def rider_logout(request):
    """Logout the rider"""
    request.session.flush()
    messages.success(request, "You have been logged out successfully.")
    return redirect("shop:rider")
@csrf_exempt
@login_required
def update_delivery_status(request, delivery_id):
    if request.method == "POST":
        data = json.loads(request.body)
        status = data.get("status")
        delivery = Delivery.objects.get(id=delivery_id, rider=request.user)
        delivery.status = status
        delivery.save()

        # Create Notification
        Notification.objects.create(
            user=request.user,
            message=f"Order {delivery.order_id} marked as {status}"
        )

        return JsonResponse({"success": True, "status": status})
    return JsonResponse({"error": "Invalid request"}, status=400)
@csrf_exempt
def rider_pickup(request, order_id):
    if request.method == "POST":
        expected_date = request.POST.get("expected_date")
        expected_time = request.POST.get("expected_time")
        try:
            order = Order.objects.get(id=order_id)
            order.status = "Picked"
            order.delivery_date = expected_date
            order.delivery_time = expected_time
            order.save()
            return JsonResponse({
                "success": True,
                "delivery_date": expected_date,
                "delivery_time": expected_time,
            })
        except Order.DoesNotExist:
            return JsonResponse({"success": False, "error": "Order not found"}, status=404)
    return JsonResponse({"success": False, "error": "Invalid request"}, status=400)

# ------------------------------------------------------------
# Update Rider Location (from JS)
# ------------------------------------------------------------
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.timezone import now
import json
from .models import Rider, Delivery, Notification
@csrf_exempt
@login_required
def update_rider_location(request):
    if request.method == "POST":
        data = json.loads(request.body)
        lat = data.get("lat")
        lng = data.get("lng")

        rider = request.user
        rider.current_lat = lat
        rider.current_lng = lng
        rider.save()

        return JsonResponse({"success": True})
    return JsonResponse({"error": "Invalid request"}, status=400)


import os, uuid, random, json, base64
from django.conf import settings
from django.core.files.storage import default_storage
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.contrib import messages
from .models import Rider
from django.views.decorators.csrf import ensure_csrf_cookie




@ensure_csrf_cookie
def test_csrf(request):
    return render(request, "test_csrf.html")

# ---------------------------
@ensure_csrf_cookie
@csrf_protect
def test_csrf(request):
    """Simple CSRF test view."""
    if request.method == "POST":
        messages.success(request, f"Form submitted OK: {request.POST.get('demo')}")
        return redirect("test_csrf")
    return render(request, "test_csrf.html")


# ---------------------------
# Helpers
# ---------------------------
def _ensure_temp_dirs():
    """Ensure MEDIA_ROOT/temp and MEDIA_ROOT/registrations exist."""
    temp_dir = os.path.join(settings.MEDIA_ROOT, "temp")
    reg_dir = os.path.join(settings.MEDIA_ROOT, "registrations")
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(reg_dir, exist_ok=True)
    return temp_dir, reg_dir


def _save_uploaded_file(uploaded_file):
    """Save uploaded file to MEDIA_ROOT/temp/ and return relative path."""
    _ensure_temp_dirs()
    uid = uuid.uuid4().hex
    filename = f"{uid}_{uploaded_file.name}"
    rel_path = os.path.join("temp", filename)
    full_path = os.path.join(settings.MEDIA_ROOT, rel_path)
    with open(full_path, "wb+") as dest:
        for chunk in uploaded_file.chunks():
            dest.write(chunk)
    return rel_path


def _save_base64_image(data, key):
    """Save base64 dataURL to MEDIA_ROOT/temp/ and return relative path."""
    if not data or not data.startswith("data:image"):
        return None
    header, encoded = data.split(",", 1)
    ext = header.split("/")[1].split(";")[0] if "/" in header else "png"
    binary = base64.b64decode(encoded)
    filename = f"temp/{uuid.uuid4().hex}_{key}.{ext}"
    full_path = os.path.join(settings.MEDIA_ROOT, filename)
    with open(full_path, "wb") as f:
        f.write(binary)
    return filename


def _generate_registration_number():
    """Simple registration number generator: UP-YYYY-<6random>"""
    return f"UP-{datetime.utcnow().year}-{random.randint(100000, 999999)}"


# ---------------------------
# Rider Signup (Multi-Step)
# ---------------------------
@ensure_csrf_cookie
@csrf_protect
def ridersignup(request):
    """
    Multi-step rider signup using session + Rider model.
    """

    # Prepare session
    if "rider_data" not in request.session:
        request.session["rider_data"] = {}
    rider_data = request.session["rider_data"]
    current_step = request.session.get("current_step", 1)

    # Get rider object
    rider_obj = None
    rider_id = request.session.get("rider_id")
    if rider_id:
        rider_obj = Rider.objects.filter(id=rider_id).first()

    # Safe date parser
    def parse_date_safe(value):
        if not value:
            return None
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except Exception:
            return None

    # JSON safe
    def to_json_safe_date(value):
        if isinstance(value, (date, datetime)):  
            return value.isoformat()
        return value


    # ----------------------------------------------------------------
    # STEP 1: Language
    # ----------------------------------------------------------------
    if "step1_next" in request.POST or "step1_save" in request.POST:
        rider_data["language"] = request.POST.get("language", "en")

        if not rider_obj:
            rider_obj = Rider.objects.create(language=rider_data["language"])
            request.session["rider_id"] = rider_obj.id
        else:
            rider_obj.language = rider_data["language"]
            rider_obj.save()

        request.session["rider_data"] = rider_data
        if "step1_next" in request.POST:
            request.session["current_step"] = 2
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 2: Personal Details
    # ----------------------------------------------------------------
    if "step2_next" in request.POST or "step2_save" in request.POST:
        rider_data.update({
            "first_name": request.POST.get("first_name", "").strip(),
            "middle_name": request.POST.get("middle_name", "").strip(),
            "last_name": request.POST.get("last_name", "").strip(),
            "father_name": request.POST.get("father_name", "").strip(),
            "personal_phone": request.POST.get("personal_phone", "").strip(),
            "personal_email": request.POST.get("personal_email", "").strip(),
            "province": request.POST.get("province", "").strip(),
            "district": request.POST.get("district", "").strip(),
            "municipality": request.POST.get("municipality", "").strip(),
            "ward_no": request.POST.get("ward_no", "").strip(),
            "tole_street": request.POST.get("tole_street", "").strip(),
        })

        if not rider_obj:
            rider_obj = Rider.objects.create(**rider_data)
            request.session["rider_id"] = rider_obj.id
        else:
            for k, v in rider_data.items():
                setattr(rider_obj, k, v)
            rider_obj.save()

        request.session["rider_data"] = rider_data
        if "step2_next" in request.POST:
            request.session["current_step"] = 3
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 3: Citizenship
    # ----------------------------------------------------------------
    if "step3_next" in request.POST or "step3_save" in request.POST:
        dob_ad = parse_date_safe(request.POST.get("dob_ad"))
        issue_date = parse_date_safe(request.POST.get("issue_date"))

        rider_data.update({
            "citizen_name": request.POST.get("citizen_name", "").strip(),
            "citizen_number": request.POST.get("citizen_number", "").strip(),
            "dob_bs": request.POST.get("dob_bs", "").strip(),
            "dob_ad": to_json_safe_date(dob_ad),
            "issue_date": to_json_safe_date(issue_date),
            "issue_place": request.POST.get("issue_place", "").strip(),
            "citizen_nin": request.POST.get("citizen_nin", "").strip(),
        })

        if request.FILES.get("citizen_front"):
            rider_data["citizen_front"] = _save_uploaded_file(request.FILES["citizen_front"])
        if request.FILES.get("citizen_back"):
            rider_data["citizen_back"] = _save_uploaded_file(request.FILES["citizen_back"])

        if rider_obj:
            rider_obj.citizen_name = rider_data["citizen_name"]
            rider_obj.citizen_number = rider_data["citizen_number"]
            rider_obj.dob_bs = rider_data["dob_bs"]
            rider_obj.dob_ad = dob_ad
            rider_obj.issue_date = issue_date
            rider_obj.issue_place = rider_data["issue_place"]
            rider_obj.citizen_nin = rider_data["citizen_nin"]
            if rider_data.get("citizen_front"):
                rider_obj.citizen_front = rider_data["citizen_front"]
            if rider_data.get("citizen_back"):
                rider_obj.citizen_back = rider_data["citizen_back"]
            rider_obj.save()

        request.session["rider_data"] = rider_data
        if "step3_next" in request.POST:
            request.session["current_step"] = 4
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 4: Vehicle Type
    # ----------------------------------------------------------------
    if "step4_next" in request.POST or "step4_save" in request.POST:
        rider_data["vehicle_type"] = request.POST.get("vehicle_type", "").strip()

        if rider_obj:
            rider_obj.vehicle_type = rider_data["vehicle_type"]
            rider_obj.save()

        request.session["rider_data"] = rider_data
        if "step4_next" in request.POST:
            request.session["current_step"] = 5
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 5: Vehicle Details
    # ----------------------------------------------------------------
    if "step5_next" in request.POST or "step5_save" in request.POST:
        rider_data.update({
            "vehicle_number": request.POST.get("vehicle_number", "").strip(),
            "vehicle_owner": request.POST.get("vehicle_owner", "").strip(),
            "vehicle_manufacturer_year": request.POST.get("manufacturer_year", "").strip(),
        })

        for field in ["insurance", "bluebook_front_owner", "tax_clearance"]:
            if request.FILES.get(field):
                rider_data[field] = _save_uploaded_file(request.FILES[field])

        if rider_obj:
            rider_obj.vehicle_number = rider_data["vehicle_number"]
            rider_obj.vehicle_owner = rider_data["vehicle_owner"]
            rider_obj.vehicle_manufacturer_year = rider_data["vehicle_manufacturer_year"]
            if rider_data.get("insurance"):
                rider_obj.insurance = rider_data["insurance"]
            if rider_data.get("bluebook_front_owner"):
                rider_obj.bluebook_front_owner = rider_data["bluebook_front_owner"]
            if rider_data.get("tax_clearance"):
                rider_obj.tax_clearance = rider_data["tax_clearance"]
            rider_obj.save()

        request.session["rider_data"] = rider_data
        if "step5_next" in request.POST:
            request.session["current_step"] = 6
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 6: License
    # ----------------------------------------------------------------
    if "step6_next" in request.POST or "step6_save" in request.POST:
        license_dob_ad = parse_date_safe(request.POST.get("license_dob_ad"))
        license_issue_date = parse_date_safe(request.POST.get("license_issue_date"))
        license_expiry_date = parse_date_safe(request.POST.get("license_expiry_date"))

        rider_data.update({
            "license_name": request.POST.get("license_name", "").strip(),
            "license_number": request.POST.get("license_number", "").strip(),
            "license_dob_bs": request.POST.get("license_dob_bs", "").strip(),
            "license_dob_ad": to_json_safe_date(license_dob_ad),
            "license_issue_date": to_json_safe_date(license_issue_date),
            "license_expiry_date": to_json_safe_date(license_expiry_date),
        })

        if request.FILES.get("license_front"):
            rider_data["license_front"] = _save_uploaded_file(request.FILES["license_front"])
        if request.FILES.get("license_back"):
            rider_data["license_back"] = _save_uploaded_file(request.FILES["license_back"])

        if rider_obj:
            rider_obj.license_name = rider_data["license_name"]
            rider_obj.license_number = rider_data["license_number"]
            rider_obj.license_dob_bs = rider_data["license_dob_bs"]
            rider_obj.license_dob_ad = license_dob_ad
            rider_obj.license_issue_date = license_issue_date
            rider_obj.license_expiry_date = license_expiry_date
            if rider_data.get("license_front"):
                rider_obj.license_front = rider_data["license_front"]
            if rider_data.get("license_back"):
                rider_obj.license_back = rider_data["license_back"]
            rider_obj.save()

        request.session["rider_data"] = rider_data
        if "step6_next" in request.POST:
            request.session["current_step"] = 7
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 7: Review
    # ----------------------------------------------------------------
    if "step7_next" in request.POST:
        request.session["current_step"] = 8
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 8: Biometric
    # ----------------------------------------------------------------
    if "step8_next" in request.POST or "step8_save" in request.POST:
        mapping = {
           "face_image_b64": "face_image",
           "thumb_r_b64": "thumb_r",
           "thumb_l_b64": "thumb_l",
    }
        for form_field, model_field in mapping.items():
            b64_data = request.POST.get(form_field)
            saved = _save_base64_image(b64_data, model_field)
            if saved:
                rider_data[model_field] = saved
                if rider_obj:
                    setattr(rider_obj, model_field, saved)
                    
            if rider_obj:
                 rider_obj.save()
                 
                 
                 
            request.session["rider_data"] = rider_data
            
            
            if "step8_next" in request.POST:
              request.session["current_step"] = 9
            return redirect("shop:ridersignup")



        
    # ----------------------------------------------------------------
    # STEP 9: Preview Confirm
    # ----------------------------------------------------------------
    if "step9_next" in request.POST:
        request.session["current_step"] = 10
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 10: Consent
    # ----------------------------------------------------------------
    if "step10_next" in request.POST:
        if not request.POST.get("consent_1") or not request.POST.get("consent_2"):
            messages.error(request, "Please accept required consents.")
            return redirect("shop:ridersignup")
        request.session["current_step"] = 11
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 11: Send OTP
    # ----------------------------------------------------------------
    if "send_otp" in request.POST:
        method = request.POST.get("contact_method")
        value = request.POST.get("contact_value", "").strip()
        otp = f"{random.randint(0, 999999):06d}"

        request.session.update({
            "signup_contact_method": method,
            "signup_contact_value": value,
            "signup_otp": otp,
            "signup_otp_ts": datetime.now(timezone.utc).isoformat(),

        })
        if method == "email":
             from django.core.mail import send_mail
             try:
                 send_mail(
                     subject="Your OTP Verification Code",
                    message=f"Your OTP is: {otp}\n\nIt is valid for 5 minutes.",
                    from_email="your_email@gmail.com",  # Replace with settings.EMAIL_HOST_USER
                    recipient_list=[value],
                    fail_silently=False,
                )
                 messages.success(request, "✅ OTP has been sent to your email.")
             except Exception as e:
                  messages.error(request, f"❌ Failed to send OTP: {e}")
                  return redirect("shop:ridersignup")
              
              
        elif method == "phone":
              messages.info(request, f"(Demo) OTP sent by SMS: {otp}")
        request.session["current_step"] = 12
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 12: Verify OTP
    # ----------------------------------------------------------------
    if "verify_otp" in request.POST:
        otp_entered = "".join([(request.POST.get(f"otp{i}") or "").strip() for i in range(1, 7)])
        stored = request.session.get("signup_otp")
        if not stored or otp_entered != str(stored).strip():
            messages.error(request, "Invalid OTP.")
            return redirect("shop:ridersignup")

        request.session["current_step"] = 13
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 13: Set Password
    # ----------------------------------------------------------------
    if "set_password" in request.POST:
        password = request.POST.get("password")
        confirm = request.POST.get("password_confirm")

        if not password or password != confirm:
            messages.error(request, "Passwords do not match.")
            return redirect("shop:ridersignup")

        if rider_obj:
            rider_obj.password = make_password(password)
            rider_obj.is_verified = True
            rider_obj.save()

        reg_num = f"RIDER-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        request.session["registration_number"] = reg_num
        request.session["current_step"] = 14
        return redirect("shop:ridersignup")

    # ----------------------------------------------------------------
    # STEP 14: Success
    # ----------------------------------------------------------------
    if "go_login" in request.POST:
        request.session.flush()
        messages.success(request, "Registration complete! Please log in.")
        return redirect("shop:rider")

    # ----------------------------------------------------------------
    # Render Page
    # ----------------------------------------------------------------
    return render(request, "shop/ridersignup.html", {
        "current_step": request.session.get("current_step", 1),
        "rider_data": request.session.get("rider_data", {}),
        "registration_number": request.session.get("registration_number"),
    })

from django.utils import timezone
from datetime import timedelta
from .models import Product, Review    # ← IMPORTANT
from django.contrib.auth.decorators import login_required

@login_required
def index(request):

    # 1. Manual trending
    manual_trending = Product.objects.filter(is_trending=True)

    # 2. Auto trending based on views
    seven_days_ago = timezone.now() - timedelta(days=7)
    auto_trending = Product.objects.filter(
        created_at__gte=seven_days_ago
    ).order_by('-views')[:10]

    # 3. Latest reviews for homepage
    reviews = Review.objects.select_related("user", "product").order_by("-created_at")[:10]

    print("🔥 REVIEW COUNT:", Review.objects.count())
    print("👉 Reviews passed to index.html:", reviews.count())

    context = {
        'manual_trending': manual_trending,
        'auto_trending': auto_trending,
        'reviews': reviews,   # ← THIS WAS MISSING!!
    }

    return render(request, 'shop/index.html', context)


# View for the first index page (index1.html)
@login_required
def index1(request):
    return render(request, 'shop/index1.html')  # Render index1.html

from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta
from .models import Product
from django.contrib.auth.decorators import login_required


from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta
from .models import Product
from django.contrib.auth.decorators import login_required
from .models import Product, Review, Wishlist
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required

@login_required
def index2(request):

    # ⭐ Trending
    manual_trending = Product.objects.filter(is_trending=True)

    seven_days_ago = timezone.now() - timedelta(days=7)
    auto_trending = Product.objects.filter(
        created_at__gte=seven_days_ago
    ).order_by('-views')[:10]

    # ⭐ Customer Reviews (latest 10)
    reviews = Review.objects.select_related("user", "product").order_by("-created_at")[:10]

    # ⭐ Wishlist IDs (REQUIRED → your page breaks without this)
    wishlist_ids = set(
        Wishlist.objects.filter(user=request.user).values_list("product_id", flat=True)
    )

    print("🔥 Reviews in DB:", Review.objects.count())
    print("👉 Sent to homepage:", reviews.count())

    return render(request, "shop/index2.html", {
        "manual_trending": manual_trending,
        "auto_trending": auto_trending,
        "reviews": reviews,
        "wishlist_ids": wishlist_ids,   # ← MISSING EARLIER (THIS FIXES TEMPLATE)
    })




def skincare(request):
    
    # Fetch the product types, ingredients, and skin types from the database for skincare
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all() 
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
    ingredient_id = request.GET.get('ingredient')
    skin_type_id = request.GET.get('skin_type')

    # Build the query to filter products for Skin Care
    products = Product.objects.filter(category__name="Skin Care")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    if ingredient_id:
        products = products.filter(ingredients__id=ingredient_id)
    if skin_type_id:
        products = products.filter(skin_type__id=skin_type_id)

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/skincare.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
    })
    
    
    
def skincare_search(request):
    # ✅ Get the search query from the URL
    search_query = request.GET.get('q', '')

    # Fetch the product types, ingredients, and skin types (for filters if needed)
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Base query: only "Skin Care" products
    products = Product.objects.filter(category__name="Skin Care")

    # ✅ Apply search filter
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Convert to data list
    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    products_data_json = json.dumps(products_data)

    # ✅ Render the same skincare.html template
    return render(request, 'shop/skincare.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'search_query': search_query,
    })

    

def skincare_search(request):
    # ✅ Get the search query from the URL
    search_query = request.GET.get('q', '')

    # Fetch the product types, ingredients, and skin types (for filters if needed)
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Base query: only "Skin Care" products
    products = Product.objects.filter(category__name="Skin Care")

    # ✅ Apply search filter
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Convert to data list
    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    products_data_json = json.dumps(products_data)

    # ✅ Render the same skincare.html template
    return render(request, 'shop/haircare.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'search_query': search_query,
    })

    

def haircare(request):
    # Fetch the product types, ingredients, and hair types from the database for haircare
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    hair_types = HairType.objects.all() 
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
    ingredient_id = request.GET.get('ingredient')
    hair_type_id = request.GET.get('hair_type')

    # Build the query to filter products for Hair Care
    products = Product.objects.filter(category__name="Hair Care")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    if ingredient_id:
        products = products.filter(ingredients__id=ingredient_id)
    if hair_type_id:
        products = products.filter(hair_type__id=hair_type_id)

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON  
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/haircare.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        'ingredients': ingredients,
        'hair_types': hair_types,
    })
from django.utils import timezone
from django.http import JsonResponse
from .models import Product

def product_details(request, product_id):
    try:
        # Fetch the product by its ID
        product = Product.objects.get(id=product_id)

        # ✅ Step 2: Increment the view count each time product details are viewed
        product.views = product.views + 1 if product.views else 1
        product.save(update_fields=['views'])

        # Get the reviews for the product
        reviews = product.reviews.all()  # All reviews related to this product
        reviews_data = []

        # Create a list of reviews data
        for review in reviews:
            reviews_data.append({
                'user': review.user.username,  # User's username who left the review
                'rating': review.rating,  # Rating given by the user
                'review_text': review.review_text,  # Review text
                'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),  # Review timestamp
            })

        # Prepare the data to send as a JSON response
        data = {
            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),  # Call the method to get average rating
            'reviews': reviews_data,  # Send reviews data

            # ✅ Keep both main image and additional images
            'images': [product.image.url] if product.image else [],
            'additional_images': [image.image.url for image in product.additional_images.all()],

            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,  # Delivery Time
            'shipping_cost': product.shipping_cost,  # Shipping cost
            'manufacturing_date': product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',
        }

        return JsonResponse(data)

    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)


def makeup(request):
    # Fetch the product types, ingredients, and hair types from the database for haircare
    product_types = ProductType.objects.all()
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
  

    # Build the query to filter products for Hair Care
    products = Product.objects.filter(category__name="Makeup")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON  
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/makeup.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        
    })

def product_details(request, product_id):
    try:
        # Fetch the product by its ID
        product = Product.objects.get(id=product_id)

        # Get the reviews for the product
        reviews = product.reviews.all()  # All reviews related to this product
        reviews_data = []

        # Create a list of reviews data
        for review in reviews:
            reviews_data.append({
                'user': review.user.username,  # User's username who left the review
                'rating': review.rating,  # Rating given by the user
                'review_text': review.review_text,  # Review text
                'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),  # Review timestamp
            })

        # Prepare the data to send as a JSON response
        data = {
            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),  # Call the method to get average rating
            'reviews': reviews_data,  # Send reviews data
            'images': [product.image.url] if product.image else [],
            'additional_images': [image.image.url for image in product.additional_images.all()],
            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,  # Delivery Time
            'shipping_cost': product.shipping_cost,  # Shipping cost
            'manufacturing_date': product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',
        }

        return JsonResponse(data)

    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)



def fragrances(request):
    # Fetch the product types, ingredients, and hair types from the database for haircare
    product_types = ProductType.objects.all()
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
  

    # Build the query to filter products for Hair Care
    products = Product.objects.filter(category__name="Fragrances")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON  
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/fragrances.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        
    })

def product_details(request, product_id):
    try:
        # Fetch the product by its ID
        product = Product.objects.get(id=product_id)

        # Get the reviews for the product
        reviews = product.reviews.all()  # All reviews related to this product
        reviews_data = []

        # Create a list of reviews data
        for review in reviews:
            reviews_data.append({
                'user': review.user.username,  # User's username who left the review
                'rating': review.rating,  # Rating given by the user
                'review_text': review.review_text,  # Review text
                'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),  # Review timestamp
            })

        # Prepare the data to send as a JSON response
        data = {
            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),  # Call the method to get average rating
            'reviews': reviews_data,  # Send reviews data
            'images': [product.image.url] if product.image else [],
            'additional_images': [image.image.url for image in product.additional_images.all()],
            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,  # Delivery Time
            'shipping_cost': product.shipping_cost,  # Shipping cost
            'manufacturing_date': product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',
        }

        return JsonResponse(data)

    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)

    
    
    
    

def mom (request):
    # Fetch the product types, ingredients, and hair types from the database for haircare
    product_types = ProductType.objects.all()
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
  

    # Build the query to filter products for Hair Care
    products = Product.objects.filter(category__name="Mom & Baby")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON  
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/mom.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        
    })

def product_details(request, product_id):
    try:
        # Fetch the product by its ID
        product = Product.objects.get(id=product_id)

        # Get the reviews for the product
        reviews = product.reviews.all()  # All reviews related to this product
        reviews_data = []

        # Create a list of reviews data
        for review in reviews:
            reviews_data.append({
                'user': review.user.username,  # User's username who left the review
                'rating': review.rating,  # Rating given by the user
                'review_text': review.review_text,  # Review text
                'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),  # Review timestamp
            })

        # Prepare the data to send as a JSON response
        data = {
            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),  # Call the method to get average rating
            'reviews': reviews_data,  # Send reviews data
            'images': [product.image.url] if product.image else [],
            'additional_images': [image.image.url for image in product.additional_images.all()],
            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,  # Delivery Time
            'shipping_cost': product.shipping_cost,  # Shipping cost
            'manufacturing_date': product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',
        }

        return JsonResponse(data)

    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)


   

def lifestyle(request):
  
    # Fetch the product types, ingredients, and hair types from the database for haircare
    product_types = ProductType.objects.all()
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
  

    # Build the query to filter products for Hair Care
    products = Product.objects.filter(category__name="Lifestyle")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON  
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/lifestyle.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        
    })

def product_details(request, product_id):
    try:
        # Fetch the product by its ID
        product = Product.objects.get(id=product_id)

        # Get the reviews for the product
        reviews = product.reviews.all()  # All reviews related to this product
        reviews_data = []

        # Create a list of reviews data
        for review in reviews:
            reviews_data.append({
                'user': review.user.username,  # User's username who left the review
                'rating': review.rating,  # Rating given by the user
                'review_text': review.review_text,  # Review text
                'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),  # Review timestamp
            })

        # Prepare the data to send as a JSON response
        data = {
            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),  # Call the method to get average rating
            'reviews': reviews_data,  # Send reviews data
            'images': [product.image.url] if product.image else [],
            'additional_images': [image.image.url for image in product.additional_images.all()],
            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,  # Delivery Time
            'shipping_cost': product.shipping_cost,  # Shipping cost
            'manufacturing_date': product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',
        }

        return JsonResponse(data)

    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)




def hygiene(request):
  
    # Fetch the product types, ingredients, and hair types from the database for haircare
    product_types = ProductType.objects.all()
    
    # Get the selected filters from the request (if any)
    product_type_id = request.GET.get('product_type')
  

    # Build the query to filter products for Hair Care
    products = Product.objects.filter(category__name="Hygiene")

    if product_type_id:
        products = products.filter(product_type__id=product_type_id)
    

    products_data = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'old_price': float(product.old_price) if product.old_price else None,
            'description': product.description,
            'images': [image.image.url for image in product.additional_images.all()]
        }
        products_data.append(product_data)

    # Convert Python list of dictionaries to JSON  
    products_data_json = json.dumps(products_data)

    # Render the template and pass the filter data to the context
    return render(request, 'shop/hygiene.html', {
        'products': products,
        'products_data_json': products_data_json,
        'product_types': product_types,
        
    })
    
def product_details_api(request, product_id):
    try:
        product = Product.objects.get(id=product_id)

        # Reviews
        reviews = product.reviews.all()
        reviews_data = [{
            'user': r.user.username,
            'rating': r.rating,
            'review_text': r.review_text,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for r in reviews]

        data = {
            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),
            'reviews': reviews_data,
            'images': [product.image.url] if product.image else [],
            'additional_images': [img.image.url for img in product.additional_images.all()],
            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,
            'shipping_cost': product.shipping_cost,
            'manufacturing_date':
                product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date':
                product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',
        }

        return JsonResponse(data)

    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)
    
    

from django.shortcuts import render, get_object_or_404
from .models import Product, Category
from django.shortcuts import render
from django.db.models import Q
from .models import Product, ProductType, Ingredient, SkinType, Wishlist

def anklets_view(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Anklets')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/anklets.html', context)


def bracelet_view(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Bracelets')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/bracelet.html', context)



def Earrings_view(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Earrings')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/Earrings.html', context)



def male_jewellery(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Male_Jewellery')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/male_jewellery.html', context)



def female_jewellery(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Female_Jewellery')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/female_jewellery.html', context)



def Rings(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Rings')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/Rings.html', context)


from .models import SearchTerm

def personalized(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Personalized')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if search_query:
        term_obj, created = SearchTerm.objects.get_or_create(term=search_query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }
    

    return render(request, 'shop/personalized.html', context)



def Nosepin(request):
    """Display all anklet products with filters and wishlist status."""

    # ✅ Base queryset: products under 'Anklets' category
    products = Product.objects.filter(category__name__iexact='Personalized')

    # ✅ Search feature
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # ✅ Sorting feature
    sort_option = request.GET.get('sort', '')
    if sort_option == 'low-to-high':
        products = products.order_by('price')
    elif sort_option == 'high-to-low':
        products = products.order_by('-price')
    elif sort_option == 'newest':
        products = products.order_by('-created_at')

    # ✅ Filters
    product_type = request.GET.get('product_type')
    ingredient = request.GET.get('ingredient')
    skin_type = request.GET.get('skin_type')
    shop_for = request.GET.get('shop_for')

    if product_type:
        products = products.filter(product_type__id=product_type)
    if ingredient:
        products = products.filter(ingredients__id=ingredient)
    if skin_type:
        products = products.filter(skin_types__id=skin_type)
    if shop_for:
        products = products.filter(shop_for__iexact=shop_for)

    # ✅ Load filter data for dropdowns
    product_types = ProductType.objects.all()
    ingredients = Ingredient.objects.all()
    skin_types = SkinType.objects.all()

    # ✅ Wishlist IDs for the current user
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': products,
        'product_types': product_types,
        'ingredients': ingredients,
        'skin_types': skin_types,
        'wishlist_ids': wishlist_ids,
        'search_query': search_query,
    }

    return render(request, 'shop/Nosepin.html', context)

from django.shortcuts import redirect

def buy_now(request):
    if request.method == "POST":
        product_id = request.POST.get("product_id")
        # You can process or save the product ID here if needed
        return redirect('shop:checkout')
    else:
        return redirect('shop:cart')







from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Cart, CartItem
# shop/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Product, Cart

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Cart, CartItem, Product
from django.shortcuts import redirect
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
import time
from .models import Cart, CartItem, Product

@login_required
def cart(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart:
        return render(request, "shop/cart.html", {
            "cart": None,
            "cart_items": [],
            "total_price": 0,
            "delivery_fee": 0,
            "grand_total": 0,
        })

    # ✅ Handle POST actions (increase, decrease, remove, buy_now)
    if request.method == "POST":
        product_id = request.POST.get("product_id")
        action = request.POST.get("action")

        if product_id and action:
            cart_item = CartItem.objects.filter(cart=cart, product_id=product_id).first()

            if action == "increase" and cart_item:
                cart_item.quantity += 1
                cart_item.save()

            elif action == "decrease" and cart_item:
                if cart_item.quantity > 1:
                    cart_item.quantity -= 1
                    cart_item.save()
                else:
                    cart_item.delete()

            elif action == "remove" and cart_item:
                cart_item.delete()

            elif action == "buy_now":
                # ✅ Store selected product in session and go to checkout
                request.session['checkout_product_id'] = product_id
                return redirect('shop:checkout')  # <-- ✅ return here stops further code execution

        # ✅ Redirect to prevent form resubmission and back-button cache issue
        return redirect(f"/cart/?_={int(time.time())}")

    # ✅ Fetch updated items
    cart_items = CartItem.objects.filter(cart=cart)

    total_price = sum(item.product.price * item.quantity for item in cart_items)
    delivery_fee = sum((item.product.shipping_cost or 0) for item in cart_items)
    grand_total = total_price + delivery_fee

    cart.total_price = total_price
    cart.delivery_fee = delivery_fee
    cart.grand_total = grand_total
    cart.save()

    return render(request, "shop/cart.html", {
        "cart_items": cart_items,
        "total_price": total_price,
        "delivery_fee": delivery_fee,
        "grand_total": grand_total,
    })
# --- Cart checkout ---
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import UserProfile  # ✅ make sure this import exists
from decimal import Decimal
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Cart, CartItem, Order, OrderItem, UserProfile, UserInformation
from decimal import Decimal
from decimal import Decimal, InvalidOperation
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from .models import Cart, CartItem, UserProfile, UserInformation, Order, OrderItem
from .models import Cart, CartItem, Order, OrderItem, UserProfile, UserInformation, Wallet, GiftCard
@login_required
def checkout_cart(request):
    user = request.user

    # ✅ Fetch or create cart
    cart, _ = Cart.objects.get_or_create(user=user)
    cart_items = CartItem.objects.filter(cart=cart)

    if not cart_items.exists():
        messages.warning(request, "Your cart is empty.")
        return redirect("shop:cart")

    # ✅ Get user info
    user_profile = UserProfile.objects.filter(user=user).first()
    user_info = UserInformation.objects.filter(user=user).first()

    # ✅ Base totals
    subtotal = sum(Decimal(item.product.price) * item.quantity for item in cart_items)
    tax = (subtotal * Decimal("0.13")).quantize(Decimal("0.01"))
    shipping_cost = Decimal("100.00")
    grand_total = (subtotal + tax + shipping_cost).quantize(Decimal("0.01"))

    # ✅ Initialize deductions
    redeemed_points = 0
    redeemed_value = Decimal("0.00")
    giftcard_used = Decimal("0.00")
    wallet_used = Decimal("0.00")

    # ✅ Wallet balance
    wallet = Wallet.objects.filter(user=user).first()
    wallet_balance = Decimal(wallet.balance if wallet else 0).quantize(Decimal("0.01"))

    # ✅ Active gift cards
    active_giftcards = GiftCard.objects.filter(
        user=user,
        is_used=False,
        expiry_date__gte=date.today()
    )

    # ==============================
    # ✅ Conversion Rate Logic for Display
    # ==============================
    membership = user_profile.membership_tier if user_profile else "Basic"
    conversion_rates = {
        "Basic": 50,
        "Bronze": 40,
        "Silver": 30,
        "Gold": 20,
        "Platinum": 10,
    }
    rate = conversion_rates.get(membership, 50)

    available_points = user_profile.reward_points if user_profile else 0
    redeemable_amount_display = (Decimal(available_points) / Decimal(rate)).quantize(Decimal("0.01"))

    # ==============================
    # ✅ POST — Handle checkout submission
    # ==============================
    if request.method == "POST":
        redeem_points_raw = request.POST.get("redeem_points", "").strip()
        selected_giftcard_code = request.POST.get("giftcard_code", "").strip()
        use_wallet = request.POST.get("use_wallet", False)

        try:
            redeem_points = int(redeem_points_raw) if redeem_points_raw else 0
        except (ValueError, TypeError):
            redeem_points = 0

        with transaction.atomic():
            # 💎 Apply Reward Points
            if user_profile and redeem_points > 0:
                redeem_points = min(redeem_points, int(user_profile.reward_points))
                conversion_rate = rate
                redeemed_value = (Decimal(redeem_points) / Decimal(conversion_rate)).quantize(Decimal("0.01"))

                # Deduct redeemed amount
                grand_total = max(Decimal("0.00"), (grand_total - redeemed_value).quantize(Decimal("0.01")))

                # Update user's reward points
                user_profile.reward_points -= redeem_points
                user_profile.update_membership_tier()
                user_profile.save()

            # 🎁 Apply Gift Card
            if selected_giftcard_code:
                giftcard = GiftCard.objects.filter(
                    user=user,
                    code=selected_giftcard_code,
                    is_used=False,
                    expiry_date__gte=date.today()
                ).first()
                if giftcard:
                    giftcard_used = Decimal(giftcard.amount or 0)
                    grand_total = max(Decimal("0.00"), (grand_total - giftcard_used).quantize(Decimal("0.01")))
                    giftcard.is_used = True
                    giftcard.save()

            # 👛 Apply Wallet Balance
            if use_wallet and wallet_balance > 0:
                wallet_used = min(wallet_balance, grand_total)
                grand_total = (grand_total - wallet_used).quantize(Decimal("0.01"))

                if wallet:
                    wallet.balance = (wallet_balance - wallet_used).quantize(Decimal("0.01"))
                    wallet.save()

            # 🧾 Create Order
            order = Order.objects.create(
                user=user,
                total_price=grand_total,
                tax=tax,
                shipping_cost=shipping_cost,
                redeemed_points=redeem_points,
                redeemed_value=redeemed_value,
                giftcard_used_amount=giftcard_used,
                wallet_used_amount=wallet_used,
                status="Pending",
                shipping_address=request.POST.get("address") or (user_info.address if user_info else ""),
            )

            # 🛍️ Create Order Items & reduce stock
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=Decimal(item.product.price),
                )
                item.product.stock = max(0, item.product.stock - item.quantity)
                item.product.save()

            # 🧹 Clear cart
            cart_items.delete()

        request.session.update({
            "subtotal": str(subtotal),
            "tax": str(tax),
            "shipping_cost": str(shipping_cost),
            "redeemed_points": redeemed_points,
            "redeemed_value": str(redeemed_value),
            "giftcard_used": str(giftcard_used),
            "wallet_used": str(wallet_used),
            "grand_total": str(grand_total),
        })

        messages.success(request, "✅ Order placed successfully! Proceed to payment.")
        return redirect("shop:payments", order_id=order.id)

    # ==============================
    # ✅ GET — Render checkout page
    # ==============================
    context = {
        "cart_items": cart_items,
        "subtotal": subtotal,
        "tax": tax,
        "shipping_cost": shipping_cost,
        "grand_total": grand_total,
        "user_info": user_info,
        "user_profile": user_profile,
        "points": available_points,
        "membership": membership,
        "rate": rate,
        "redeemable_amount_display": redeemable_amount_display,
        "wallet_balance": wallet_balance,
        "giftcards": active_giftcards,
    }

    return render(request, "shop/checkout.html", context)

# --- Single Product Buy Now checkout ---
@login_required
def checkout_single(request, product_id):
    from decimal import Decimal
    from django.shortcuts import get_object_or_404

    product = get_object_or_404(Product, id=product_id)

    if product.stock <= 0:
        messages.error(request, f"❌ '{product.name}' is out of stock.")
        return redirect('shop:cart')

    shipping_cost = Decimal(100)
    tax_rate = Decimal('0.13')
    discount = Decimal(0)

    total_price = Decimal(product.price)
    tax = total_price * tax_rate
    grand_total = total_price + shipping_cost + tax - discount

    try:
        user_info = UserInformation.objects.get(user=request.user)
    except UserInformation.DoesNotExist:
        user_info = None

    if request.method == 'POST':
        shipping_address = request.POST.get('shipping_address') or (user_info.address if user_info else '')

        order = Order.objects.create(
            user=request.user,
            total_price=grand_total,
            shipping_address=shipping_address,
            shipping_cost=shipping_cost,
            tax=tax,
            status='Pending',
        )
        OrderItem.objects.create(order=order, product=product, quantity=1, price=product.price)
        product.stock -= 1
        product.save()

        messages.success(request, "✅ Order placed successfully!")
        return redirect('shop:payments', order_id=order.id)

    return render(request, 'shop/checkout.html', {
        'cart_items': [{'product': product, 'quantity': 1, 'total_price': total_price}],
        'total_price': total_price,
        'shipping_cost': shipping_cost,
        'tax': tax,
        'discount': discount,
        'grand_total': grand_total,
        'user_info': user_info,
        'single_product': True,
    })
    
    
def signup(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        address = request.POST.get("address")
        password = request.POST.get("password")

        request.session['signup_data'] = {
            "name": name,
            "email": email,
            "phone": phone,
            "address": address,
            "password": password,
        }

        request.session.modified = True

        return redirect("shop:send_otp_signup")

    return render(request, "shop/signup.html")
import requests
from django.http import JsonResponse
from django.conf import settings
import requests
from django.http import JsonResponse
from django.conf import settings

def reverse_geocode(request):
    lat = request.GET.get("lat")
    lon = request.GET.get("lon")

    if not lat or not lon:
        return JsonResponse({"error": "Missing lat/lon"}, status=400)

    api_key = settings.GOOGLE_API_KEY

    url = (
        f"https://maps.googleapis.com/maps/api/geocode/json?"
        f"latlng={lat},{lon}&key={api_key}"
    )

    response = requests.get(url)
    data = response.json()

    if data.get("status") != "OK":
        return JsonResponse({"error": data.get("error_message", "Failed")}, status=400)

    result = data["results"][0]
    components = result.get("address_components", [])

    def get_component(type_name):
        return next((c["long_name"] for c in components if type_name in c["types"]), "")

    house_number = get_component("street_number")
    road = get_component("route")
    area = get_component("sublocality_level_1")
    city = get_component("locality") or get_component("administrative_area_level_3")
    district = get_component("administrative_area_level_2")
    state = get_component("administrative_area_level_1")
    country = get_component("country")
    pincode = get_component("postal_code")

    # 🟢 Build a clean "smart" address (No plus codes)
    parts = [
        house_number,
        road,
        area,
        city,
        district,
        state,
        pincode,
        country,
    ]

    final_address = ", ".join([p for p in parts if p])

    # Fallback if nothing except full_address exists
    if not final_address:
        final_address = result.get("formatted_address", "").replace("Plus Code", "")

    return JsonResponse({
        "full_address": final_address,
        "raw_google_address": result.get("formatted_address", ""),
        "house_number": house_number,
        "road": road,
        "area": area,
        "city": city,
        "district": district,
        "state": state,
        "country": country,
        "pincode": pincode,
    })



def generate_otp():
    return random.randint(100000, 999999)
from django.core.mail import send_mail
from django.contrib import messages
import random

def generate_otp():
    return random.randint(100000, 999999)


def signup_submit(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        password = request.POST.get("password")
        address = request.POST.get("address")

        # Validation
        if not (name and email and phone and password and address):
            messages.error(request, "All fields are required.")
            return redirect("shop:signup")

        # Save all signup data into session
        request.session["signup_data"] = {
            "name": name,
            "email": email,
            "phone": phone,
            "password": password,
            "address": address
        }

        # Redirect to OTP sender
        return redirect("shop:send_otp_signup")

    return redirect("shop:signup")

def send_otp_signup(request):

    signup_data = request.session.get('signup_data')

    if not signup_data:
        messages.error(request, "Session expired. Please fill the signup form again.")
        return redirect("shop:signup")

    email = signup_data['email']
    phone = signup_data['phone']

    otp = str(generate_otp())
    request.session['otp'] = otp

    # Try email first
    try:
        send_mail(
            subject="UNI PICK - Your OTP Code",
            message=f"Your OTP is {otp}",
            from_email="noreply@unipick.com",
            recipient_list=[email],
            fail_silently=False,
        )
        messages.success(request, f"OTP sent to email {email}")
        return redirect("shop:verify_otp_signup")

    except Exception as e:
        print("Email failed:", e)

    # Send SMS if email fails
    messages.success(request, f"Email failed. OTP sent to phone {phone}")
    return redirect("shop:verify_otp_signup")



from django.http import JsonResponse
from django.contrib.auth import get_user_model

User = get_user_model()

def check_user_exists(request):
    email = request.GET.get("email")
    phone = request.GET.get("phone")

    # DEFAULT
    exists = False

    # If checking email
    if email:
        exists = User.objects.filter(email=email).exists()

    # If checking phone
    if phone:
        exists = User.objects.filter(phone=phone).exists()

    return JsonResponse({"exists": exists})


from django.http import JsonResponse
from django.contrib.auth import get_user_model

User = get_user_model()


from django.contrib.auth.hashers import make_password
from django.contrib.auth import get_user_model
User = get_user_model()

def verify_otp_signup(request):
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        actual_otp = request.session.get('otp')
        signup_data = request.session.get('signup_data')

        if not signup_data:
            messages.error(request, "Session expired. Please sign up again.")
            return redirect('shop:signup')

        if entered_otp == actual_otp:

            # If user already exists → prevent duplicate error
            User.objects.filter(email=signup_data['email']).delete()
            Signup.objects.filter(email=signup_data['email']).delete()

            # Create user
            user = User.objects.create(
                username=signup_data['email'],
                email=signup_data['email'],
                first_name=signup_data['name'],
                password=make_password(signup_data['password']),
            )

            # Create Signup object safely
            Signup.objects.create(
                user=user,
                full_name=signup_data['name'],
                phone=signup_data['phone'],
                email=signup_data['email'],
                address=signup_data['address']
            )

            # Clear session
            request.session.pop('signup_data', None)
            request.session.pop('otp', None)

            messages.success(request, "Account created successfully!")
            return redirect("shop:login")

        else:
            messages.error(request, "Invalid OTP. Please try again.")

    return render(request, 'shop/verify_otp.html')

from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
import random

User = get_user_model()   # <<< IMPORTANT


def forgot_password_page(request):
    return render(request, "shop/forgot_password.html")

from django.core.mail import send_mail
from django.conf import settings

def send_reset_otp(request):
    email = request.GET.get("email")
    if not email:
        return JsonResponse({"error": "Email required"}, status=400)

    if not User.objects.filter(email=email).exists():
        return JsonResponse({"error": "Email not registered"}, status=404)

    otp = random.randint(100000, 999999)

    request.session["reset_email"] = email
    request.session["reset_otp"] = str(otp)

    # SEND EMAIL
    try:
        send_mail(
            subject="UNI PICK - Password Reset OTP",
            message=f"Your password reset OTP is: {otp}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception as e:
        return JsonResponse({"error": "Email sending failed", "details": str(e)}, status=500)

    return JsonResponse({"success": True, "message": "OTP sent to email"})



def verify_reset_otp(request):
    otp_entered = request.GET.get("otp")
    if not otp_entered:
        return JsonResponse({"error": "OTP required"}, status=400)

    real_otp = str(request.session.get("reset_otp"))

    if otp_entered != real_otp:
        return JsonResponse({"error": "Invalid OTP"}, status=400)

    return JsonResponse({"success": True})


def reset_password(request):
    password = request.GET.get("password")
    email = request.session.get("reset_email")

    if not email:
        return JsonResponse({"error": "Session expired"}, status=400)

    user = User.objects.get(email=email)
    user.password = make_password(password)
    user.save()

    request.session.pop("reset_email", None)
    request.session.pop("reset_otp", None)

    return JsonResponse({"success": True})





# Admin view
def admin(request):
    
    return render(request, 'shop/admin.html')


# Wishlist view
def wishlist(request):
    return render(request, 'shop/wishlist.html')
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db import transaction
from .models import UserProfile, Wallet

# views.py
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def checkout_single(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if product.stock <= 0:
        messages.error(request, f"❌ '{product.name}' is out of stock.")
        return redirect('shop:cart')

    shipping_cost = Decimal(100)
    tax_rate = Decimal('0.13')
    discount = Decimal(0)

    subtotal = Decimal(product.price)
    tax = (subtotal * tax_rate).quantize(Decimal("0.01"))
    grand_total = (subtotal + shipping_cost + tax - Decimal(discount)).quantize(Decimal("0.01"))

    try:
        user_info = UserInformation.objects.get(user=request.user)
    except UserInformation.DoesNotExist:
        user_info = None

    if request.method == 'POST':
        shipping_address = request.POST.get('shipping_address') or (user_info.address if user_info else '')
        order = Order.objects.create(
            user=request.user,
            total_price=grand_total,
            shipping_address=shipping_address,
            shipping_cost=shipping_cost,
            tax=tax,
            status='Pending',
        )
        OrderItem.objects.create(order=order, product=product, quantity=1, price=product.price)
        product.stock = max(0, product.stock - 1)
        product.save()
        messages.success(request, "✅ Order placed successfully!")
        return redirect('shop:payments', order_id=order.id)

    # === image resolution (robust) ===
    product_image = None
    try:
        # prefer ProductImage with is_main_image=True
        main_img_obj = product.additional_images.filter(is_main_image=True).first()
        if main_img_obj and getattr(main_img_obj, "image", None):
            product_image = main_img_obj.image.url
        else:
            # fallback to first additional image
            first_img = product.additional_images.first()
            if first_img and getattr(first_img, "image", None):
                product_image = first_img.image.url
            else:
                # fallback to Product.image
                if getattr(product, "image", None):
                    product_image = product.image.url
    except Exception:
        # final safe fallback - static placeholder
        product_image = None

    # If still None use static placeholder path (template will handle if None)
    if not product_image:
        product_image = None  # keep None to let template use {% static %} fallback

    context = {
        'cart_items': [{
            'product': product,
            'quantity': 1,
            'total_price': subtotal,
            'image': product_image,   # <-- crucial: explicit image url or None
        }],
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'tax': tax,
        'discount': discount,
        'grand_total': grand_total,
        'user_info': user_info,
        'single_product': True,
    }
    return render(request, 'shop/checkout.html', context)

@login_required
def Account(request):
    user = request.user

    with transaction.atomic():
        profile, created = UserProfile.objects.select_for_update().get_or_create(user=user)
        profile.refresh_from_db()
        profile.update_membership_tier()

        # ✅ Fetch or create wallet for this user
        wallet, _ = Wallet.objects.get_or_create(user=user)

    context = {
        "user": user,
        "points": profile.reward_points,
        "membership": profile.membership_tier,
        "validity": profile.membership_valid_until,
        "balance": wallet.balance,  # ✅ real numeric value
    }

    return render(request, "shop/Account.html", context)

# Order tracking view
@login_required
def tracking(request, order_id):
    try:
        order = get_object_or_404(Order, id=order_id)
        return render(request, 'shop/tracking.html', {'order': order})

    except Exception as e:
        logger.error(f"Error in order tracking view: {e}")
        return redirect('shop:cart')
    
    
    
@login_required
def orders(request):
    """Display all orders of the logged-in user"""
    user_orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related('items__product')
        .order_by('-created_at')
    )

    return render(request, 'shop/orders.html', {'orders': user_orders})


from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from .models import Order, CustomerNotification  # adjust import if needed

@login_required
def order_details(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = order.items.select_related("product").all() if hasattr(order, "items") else []
    rider = getattr(order, "assigned_rider", None)
    notifications = CustomerNotification.objects.filter(order=order).order_by("created_at")

    # ✅ Mark already reviewed products
    for item in order_items:
        item.already_reviewed = Review.objects.filter(
            order_item=item,
            product=item.product,
            user=request.user
        ).exists()

    # ✅ Check if rider reviewed
    rider_reviewed = RiderReview.objects.filter(order=order, user=request.user).exists()

    # ✅ Determine if all reviews done
    all_products_reviewed = all(item.already_reviewed for item in order_items)
    all_reviewed = all_products_reviewed and rider_reviewed

    # ✅ Auto mark order as reviewed once all done
    if all_reviewed and not order.is_reviewed:
        order.is_reviewed = True
        order.save(update_fields=["is_reviewed"])

    # ✅ Show popup only if delivered, not reviewed yet
    show_review_popup = (order.status == "Delivered") and not order.is_reviewed

    # ✅ Friendly order message
    if order.status == "Delivered":
        if order.delivered_time:
            message = f"✅ Order delivered on {order.delivered_time.strftime('%B %d, %Y %I:%M %p')}"
        else:
            message = "✅ Order delivered successfully."
    elif order.status == "Cancelled":
        cancelled_by = "Rider" if getattr(order, "cancelled_by_rider", False) else "Admin"
        cancelled_time = (
            order.cancelled_time.strftime("%B %d, %Y %I:%M %p") if order.cancelled_time else ""
        )
        message = f"❌ Order cancelled by {cancelled_by}<br>Reason: {order.cancelled_reason}<br>Time: {cancelled_time}"
    else:
        message = ""

    return render(request, "shop/order_details.html", {
        "order": order,
        "order_items": order_items,
        "rider": rider,
        "message": message,
        "notifications": notifications,
        "show_review_popup": show_review_popup,
    })

from django.utils import timezone
from decimal import Decimal
from django.db.models import Q

@login_required
def giftcards(request):
    user = request.user
    now = timezone.now()

    # Include cards assigned directly to user OR their email
    base_filter = Q(user=user) | Q(email=user.email)

    # 🟢 Active = Not used + Not expired
    active_cards = GiftCard.objects.filter(
        base_filter,
        is_used=False,
        expiry_date__gte=now
    )

    # ⚪ Used cards
    used_cards = GiftCard.objects.filter(
        base_filter,
        is_used=True
    )

    # 🔴 Expired cards
    expired_cards = GiftCard.objects.filter(
        base_filter,
        is_used=False,
        expiry_date__lt=now
    )

    context = {
        "active_cards": active_cards,
        "used_cards": used_cards,
        "expired_cards": expired_cards,
    }

    return render(request, "shop/giftcards.html", context)



def help(request):
    return render(request, 'shop/help.html')



from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from decimal import Decimal
from .models import Order, Refund, OrderItem

@login_required
def refund(request):
    order_id = request.GET.get("order")
    items_param = request.GET.get("items", "")
    reason = request.GET.get("reason", "")
    request_type = request.GET.get("type", "refund").lower()  # refund / return / replacement

    # --------- CASE 1: No order → show history ---------
    if not order_id:
        refunds = (
            Refund.objects.filter(user=request.user)
            .select_related("order")
            .prefetch_related("order__items__product")
            .order_by("-request_date")
        )
        return render(request, "shop/refund.html", {
            "refunds": refunds,
            "order": None,
            "request_type": request_type,
        })

    # --------- CASE 2: Order details page ---------
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Parse selected items from query params
    item_ids = [int(i) for i in items_param.split(",") if i.isdigit()]
    selected_items = (
        OrderItem.objects.filter(id__in=item_ids, order=order).select_related("product")
        if item_ids else order.items.all()
    )

    # Refund calculation
    total_amount = sum(float(item.price) * item.quantity for item in selected_items)
    shipping_cost = float(order.shipping_cost or 0)
    cod_charge = 10.0 if order.payment_method.lower() == "cod" else 0.0

    refundable_amount = (
        0.0 if request_type == "replacement"
        else max(total_amount - shipping_cost - cod_charge, 0)
    )

    # --------- CASE 3: SUBMIT FORM ---------
    if request.method == "POST":
        posted_items = request.POST.getlist("selected_items")
        posted_reason = request.POST.get("reason", "Not specified")

        if not posted_items:
            posted_items = [str(i.id) for i in selected_items]

        for item_id in posted_items:
            item = get_object_or_404(OrderItem, id=item_id, order=order)

            item_total = float(item.price) * item.quantity
            per_item_shipping = shipping_cost / max(order.items.count(), 1)
            per_item_cod = cod_charge / max(order.items.count(), 1)

            refund_amount = (
                0.0 if request_type == "replacement"
                else max(item_total - per_item_shipping - per_item_cod, 0)
            )

            refund_obj = Refund.objects.create(
                user=request.user,
                order=order,
                reason=posted_reason,
                refund_amount=refund_amount,
                status="REFUND_REQUESTED",
                request_type=request_type.capitalize(),
            )

            # --------- UniPick Cash Auto Wallet Update ----------
            if getattr(order, "refund_method", "") == "unipick_cash":
                profile = request.user.userprofile
                profile.balance += refund_amount
                profile.save()
                refund_obj.status = "PROCESSED"
                refund_obj.save()

        # --------- Update Order Status ----------
        if request_type == "replacement":
            order.status = "Replacement Requested"
            order.is_replacement_requested = True

        elif request_type == "refund" or request_type == "return":
            order.status = "Return Requested"
            order.is_return_requested = True

        order.save()

        return redirect("shop:refund")

    # --------- Always show refund history below ---------
    refunds = (
        Refund.objects.filter(user=request.user)
        .select_related("order")
        .prefetch_related("order__items__product")
        .order_by("-request_date")
    )

    context = {
        "order": order,
        "refunds": refunds,
        "selected_items": selected_items,
        "reason": reason,
        "request_type": request_type.capitalize(),
        "total_amount": total_amount,
        "shipping_cost": shipping_cost,
        "cod_charge": cod_charge,
        "refundable_amount": refundable_amount,
    }

    return render(request, "shop/refund.html", context)




@login_required
@login_required
def addresses(request):
    if request.method == "POST":
        label = request.POST.get("label")
        address_line = request.POST.get("address_line")
        city = request.POST.get("city")
        state = request.POST.get("state")
        postal_code = request.POST.get("postal_code")
        latitude = request.POST.get("latitude")
        longitude = request.POST.get("longitude")

        # ✅ Convert empty strings to None (avoid decimal conversion error)
        latitude = latitude.strip() if latitude and latitude.strip() != "" else None
        longitude = longitude.strip() if longitude and longitude.strip() != "" else None

        # ✅ Create the address safely
        Address.objects.create(
            user=request.user,
            label=label,
            address_line=address_line,
            city=city,
            state=state,
            postal_code=postal_code,
            latitude=latitude,
            longitude=longitude
        )

        return redirect("shop:addresses")

    # 🧾 Show user's saved addresses
    addresses = Address.objects.filter(user=request.user)
    return render(request, "shop/addresses.html", {"addresses": addresses})


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from .models import Signup
from .forms import UserForm, UserProfileForm
from .models import Product, Order, UserProfile
from .models import UserProfile 
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from .models import UserProfile
from .forms import UserForm, UserProfileForm

@login_required
def profile(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)

    if request.method == "POST":
        user_form = UserForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        selected_avatar = request.POST.get("selected_avatar")

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile = profile_form.save(commit=False)
            if selected_avatar:
                profile.selected_avatar = selected_avatar
            profile.save()

            # ✅ For AJAX (when saving through JS)
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({
                    "full_name": f"{user.first_name} {user.last_name}".strip(),
                    "email": user.email,
                    "phone": profile.phone or "",
                    "address": profile.address or "",
                    "selected_avatar": profile.selected_avatar or "",
                }) 

            messages.success(request, "Profile updated successfully!")
            return redirect("shop:profile")

        else:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"error": "Invalid form data"}, status=400)

    else:
        user_form = UserForm(instance=user)
        profile_form = UserProfileForm(instance=profile)

    return render(request, "shop/profile.html", {
        "user_form": user_form,
        "profile_form": profile_form,
        "profile": profile,
        "user": user,
        "full_name": f"{user.first_name} {user.last_name}".strip(),
        "email": user.email,
    })
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from .models import UserProfile
from .models import UserProfile, RewardTransaction
@login_required
def rewards(request):
    try:
        profile = UserProfile.objects.get(user=request.user)
        transactions = RewardTransaction.objects.filter(user=request.user).order_by('-created_at')
    except UserProfile.DoesNotExist:
        profile = None
        transactions = []

    context = {
        'profile': profile,
        'transactions': transactions,  # ✅ same as template
    }
    return render(request, 'shop/rewards.html', context)


from django.shortcuts import render, get_object_or_404
from decimal import Decimal
from .models import Order, OrderItem
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import io
from .models import Order, OrderItem, SavedPaymentMethod 

@login_required
def payment_management(request):
    user = request.user
    orders = Order.objects.filter(user=user).order_by('-created_at')
    methods = SavedPaymentMethod.objects.filter(user=user)
    refunds = Refund.objects.filter(user=user).order_by('-request_date')

    if request.method == "POST":
        action = request.POST.get("action")

        # Add new payment method
        if action == "add_method":
            method_type = request.POST.get("method_type")
            name_on_card = request.POST.get("name_on_card")
            card_number = request.POST.get("card_number")
            expiry_date = request.POST.get("expiry_date")
            upi_id = request.POST.get("upi_id")
            bank_account = request.POST.get("bank_account")

            SavedPaymentMethod.objects.create(
                user=user,
                payment_type=method_type,
                name_on_card=name_on_card,
                card_number=card_number if card_number else None,
                expiry_date=expiry_date if expiry_date else None,
                upi_id=upi_id if upi_id else None,
                bank_account=bank_account if bank_account else None,
            )
            messages.success(request, "Payment method added successfully!")

        # Remove method
        elif action == "remove_method":
            method_id = request.POST.get("method_id")
            SavedPaymentMethod.objects.filter(id=method_id, user=user).delete()
            messages.success(request, "Payment method removed successfully!")

        # Set default
        elif action == "set_default":
            method_id = request.POST.get("method_id")
            SavedPaymentMethod.objects.filter(user=user).update(is_default=False)
            SavedPaymentMethod.objects.filter(id=method_id, user=user).update(is_default=True)
            messages.success(request, "Default payment method updated.")

        return redirect("shop:payment_management")

    context = {
        "orders": orders,
        "methods": methods,
        "refunds": refunds,
    }
    return render(request, "shop/payment_management.html", context)


# ✅ Download Payment Receipt
@login_required
def download_payment_receipt(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    p.setTitle(f"Payment Receipt - Order {order.id}")

    p.drawString(100, 800, f"EverPick - Payment Receipt")
    p.drawString(100, 780, f"Order ID: #{order.id}")
    p.drawString(100, 760, f"Payment Method: {order.get_payment_method_display()}")
    p.drawString(100, 740, f"Status: {order.status}")
    p.drawString(100, 720, f"Amount Paid: ₹{order.total_price}")
    p.drawString(100, 700, f"Date: {order.created_at.strftime('%Y-%m-%d %H:%M')}")
    p.drawString(100, 670, f"Thank you for shopping with EverPick!")

    p.showPage()
    p.save()
    buffer.seek(0)

    return FileResponse(buffer, as_attachment=True, filename=f"PaymentReceipt_Order_{order.id}.pdf")



def suggest_products(request):
    user = request.user
    search_query = request.GET.get('q', '')  # optional search text
    suggestions = []

    # if user searched recently or gave a query
    if search_query:
        suggestions = Product.objects.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        ).distinct()[:10]

    # fallback — if no query or no results
    if not suggestions:
        suggestions = Product.objects.order_by('-id')[:10]  # latest products as fallback

    context = {
        'suggestions': suggestions,
        'search_query': search_query,
    }
    return render(request, 'shop/suggest.html', context)

@login_required
def delete_account(request):
    """Allow user to delete their own account safely."""
    user = request.user

    if request.method == "POST":
        user.delete()
        messages.success(request, "Your account has been deleted successfully.")
        return redirect('shop:home')  # Redirect to homepage or signup page after deletion

    return render(request, 'shop/delete_account.html', {'user': user})

from django.contrib.auth import logout
def logout(request):
    """Log the user out and redirect to homepage."""
    logout(request)
    return redirect('shop:login')


from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Product, Cart, CartItem

@login_required
def add_to_cart(request, product_id):
    if request.method == 'GET' and request.headers.get('x-requested-with') == 'XMLHttpRequest':
        try:
            product = Product.objects.get(id=product_id)

            # ✅ Correct place for this line
            cart, created = Cart.objects.get_or_create(user=request.user)

            cart_item = cart.items.filter(product=product).first()
            if cart_item:
                cart_item.quantity += 1
                cart_item.save()
            else:
                CartItem.objects.create(cart=cart, product=product, quantity=1)

            cart_count = sum(item.quantity for item in cart.items.all())
            return JsonResponse({'status': 'success', 'cart_count': cart_count})

        except Product.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Product not found.'}, status=404)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

    return JsonResponse({'status': 'error', 'message': 'Invalid request.'}, status=400)



@csrf_exempt
@login_required
def update_cart(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            product_id = data.get("product_id")
            quantity = int(data.get("quantity", 1))

            cart, _ = Cart.objects.get_or_create(user=request.user)
            cart_item = CartItem.objects.filter(cart=cart, product_id=product_id).first()

            if not cart_item:
                return JsonResponse({"success": False, "message": "Item not found in cart"})

            if quantity < 1:
                cart_item.delete()
            else:
                cart_item.quantity = quantity
                cart_item.save()

            # ✅ Recalculate totals dynamically
            cart_items = cart.items.all()
            subtotal = sum(i.product.price * i.quantity for i in cart_items)
            delivery_fee = sum((i.product.shipping_cost or 0) for i in cart_items)
            grand_total = subtotal + delivery_fee

            # ✅ Update cart model
            cart.total_price = subtotal
            cart.delivery_fee = delivery_fee
            cart.grand_total = grand_total
            cart.save()

            # ✅ Updated item total
            updated_item_total = cart_item.product.price * cart_item.quantity + cart_item.product.shipping_cost

            return JsonResponse({
                "success": True,
                "subtotal": float(subtotal),
                "delivery_fee": float(delivery_fee),
                "grand_total": float(grand_total),
                "updated_item_total": float(updated_item_total),
            })

        except Exception as e:
            return JsonResponse({"success": False, "message": str(e)})

    return JsonResponse({"success": False, "message": "Invalid request"})



@csrf_exempt
@login_required
def remove_from_cart(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        product_id = data.get('product_id')

        cart = Cart.objects.filter(user=request.user).first()
        if not cart:
            return JsonResponse({'success': False, 'message': 'Cart not found'})

        CartItem.objects.filter(cart=cart, product_id=product_id).delete()

        return JsonResponse({
            'success': True,
            'total_items': cart.total_items(),
            'total_price': float(cart.total_price())
        })
        
        
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from decimal import Decimal
from .models import Order, OrderItem, SavedPaymentMethod


@login_required
def payments(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = OrderItem.objects.filter(order=order)

    # ✅ Base amounts
    total_price = Decimal(order.total_price or sum(
        (Decimal(item.price) * item.quantity) for item in order_items
    )).quantize(Decimal("0.01"))

    shipping_cost = Decimal(order.shipping_cost or 0).quantize(Decimal("0.01"))
    tax = Decimal(order.tax or 0).quantize(Decimal("0.01"))

    # ✅ Redeemed info
    redeemed_value = Decimal(order.redeemed_value or request.session.get("redeemed_value", "0.00")).quantize(Decimal("0.01"))
    redeemed_points = int(order.redeemed_points or request.session.get("redeemed_points", 0))

    # ✅ Wallet and Giftcards
    wallet = Wallet.objects.filter(user=request.user).first()
    wallet_balance = wallet.balance if wallet else Decimal("0.00")

    active_giftcards = GiftCard.objects.filter(
        user=request.user,
        is_used=False,
        expiry_date__gte=order.created_at.date()
    )
    total_giftcard_value = sum(card.amount for card in active_giftcards if card.amount)

    # ✅ Selected payment method
    selected_method = request.POST.get("selected_method") or order.payment_method or "COD"
    cod_charge = Decimal("10.00") if selected_method == "COD" else Decimal("0.00")

    # ✅ Base subtotal
    subtotal = total_price + shipping_cost + tax + cod_charge

    # ✅ Retrieve applied values directly from session (no reapplication)
    redeemed_applied = redeemed_value
    wallet_applied = Decimal(request.session.get("wallet_used", "0.00")).quantize(Decimal("0.01"))
    giftcard_applied = Decimal(request.session.get("giftcard_used", "0.00")).quantize(Decimal("0.01"))

    # ✅ Grand total consistent with checkout
    grand_total = Decimal(request.session.get("grand_total", subtotal)).quantize(Decimal("0.01"))

    saved_methods = SavedPaymentMethod.objects.filter(user=request.user).order_by("-added_on")

    # ==============================
    # ✅ Handle Confirm Order
    # ==============================
    if request.method == "POST" and "confirm_order" in request.POST:
        # Deduct wallet if used
        if wallet and wallet_applied > 0:
            wallet.balance = (wallet.balance - wallet_applied).quantize(Decimal("0.01"))
            wallet.save()

        # Mark used gift cards
        remaining_gift = giftcard_applied
        for card in active_giftcards:
            if remaining_gift > 0:
                remaining_gift -= Decimal(card.amount or 0)
                card.is_used = True
                card.save()
                if remaining_gift <= 0:
                    break

        # Update order
        order.status = "Pending"
        order.payment_method = selected_method
        order.total_price = grand_total
        order.save()

        messages.success(request, "✅ Your order has been confirmed successfully!")
        return redirect("shop:orders")

    # ==============================
    # ✅ Context for Template
    # ==============================
    context = {
        "order": order,
        "cart_items": order_items,
        "total_price": total_price,
        "shipping_cost": shipping_cost,
        "tax": tax,
        "redeemed_value": redeemed_value,
        "redeemed_points": redeemed_points,
        "wallet_balance": wallet_balance,
        "wallet_used": wallet_applied,
        "giftcards": active_giftcards,
        "giftcard_used": giftcard_applied,
        "total_giftcard_value": total_giftcard_value,
        "selected_method": selected_method,
        "cod_charge": cod_charge,
        "grand_total": grand_total,
        "saved_methods": saved_methods,
    }

    return render(request, "shop/payments.html", context)


import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Product, Wishlist

# ✅ Toggle Wishlist (Instant add/remove)
@login_required
def toggle_wishlist(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            product_id = data.get("product_id")
            product = get_object_or_404(Product, id=product_id)

            wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)

            if created:
                return JsonResponse({"status": "added"})
            else:
                wishlist_item.delete()
                return JsonResponse({"status": "removed"})
        except Exception as e:
            print("❌ Wishlist error:", e)
            return JsonResponse({"status": "error", "message": str(e)}, status=400)

    return JsonResponse({"status": "error", "message": "Invalid request"}, status=400)




# ✅ Display Wishlist Page
@login_required
def wishlist_view(request):
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related("product")
    print(f"🟢 Wishlist items for {request.user.username}: {wishlist_items.count()}")
    return render(request, "shop/wishlist.html", {"wishlist_items": wishlist_items})




from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, Cart
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .models import Product, Cart, Order, OrderItem, UserProfile, UserInformation
@login_required
def buy_now_checkout(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    user = request.user

    # ---------------------- FORCE IMAGE VIA URL PARAM ----------------------
    if "image" not in request.GET:
        # Get main image
        try:
            main_img = product.additional_images.filter(is_main_image=True).first()
            img_url = main_img.image.url if main_img else (
                product.image.url if product.image else "/static/images/placeholder.png"
            )
        except:
            img_url = product.image.url if product.image else "/static/images/placeholder.png"

        # Preserve suggested products if present
        suggested_raw = request.GET.get("suggested", "")
        suggested_part = f"&suggested={suggested_raw}" if suggested_raw else ""

        return redirect(
            f"{request.path}?image={img_url}&name={product.name}&price={product.price}{suggested_part}"
        )
    # ----------------------------------------------------------------------


    # Suggested products via ?suggested=1,2,3
    suggested_qs = []
    suggested_param = request.GET.get("suggested", "")
    suggested_ids = [int(s) for s in suggested_param.split(",") if s.isdigit()]
    if suggested_ids:
        suggested_qs = list(Product.objects.filter(id__in=suggested_ids))

    # Calculate totals
    subtotal = Decimal(product.price) + sum(Decimal(p.price) for p in suggested_qs)
    tax = (subtotal * Decimal("0.13")).quantize(Decimal("0.01"))
    shipping_cost = Decimal("100.00")
    grand_total = (subtotal + tax + shipping_cost).quantize(Decimal("0.01"))

    user_profile = UserProfile.objects.filter(user=user).first()
    user_info = UserInformation.objects.filter(user=user).first()

    redeemed_points = 0
    redeemed_value = Decimal("0.00")

    # ---------------------- POST: PLACE ORDER ----------------------
    if request.method == "POST":
        redeem_points_raw = request.POST.get("redeem_points", "").strip()
        try:
            redeem_points = int(redeem_points_raw) if redeem_points_raw else 0
        except:
            redeem_points = 0

        with transaction.atomic():

            # Apply reward points
            if user_profile and redeem_points > 0:
                redeem_points = min(redeem_points, int(user_profile.reward_points))
                conversion_rate = user_profile.get_conversion_rate() or 50

                redeemed_value = (Decimal(redeem_points) / Decimal(conversion_rate)).quantize(Decimal("0.01"))
                grand_total = max(Decimal("0.00"), (grand_total - redeemed_value).quantize(Decimal("0.01")))

                user_profile.reward_points = max(0, user_profile.reward_points - redeem_points)
                user_profile.update_membership_tier()
                user_profile.save()

            # Create order
            order = Order.objects.create(
                user=user,
                total_price=grand_total,
                tax=tax,
                shipping_cost=shipping_cost,
                redeemed_points=redeemed_points,
                redeemed_value=redeemed_value,
                status="Pending",
                shipping_address=request.POST.get("address") or (user_info.address if user_info else ""),
            )

            # Add main product
            OrderItem.objects.create(order=order, product=product, quantity=1, price=Decimal(product.price))
            product.stock = max(0, product.stock - 1)
            product.save()

            # Add suggested products
            for p in suggested_qs:
                OrderItem.objects.create(order=order, product=p, quantity=1, price=Decimal(p.price))
                p.stock = max(0, p.stock - 1)
                p.save()

        # Save session summary
        request.session["subtotal"] = str(subtotal)
        request.session["tax"] = str(tax)
        request.session["shipping_cost"] = str(shipping_cost)
        request.session["redeemed_points"] = int(redeemed_points)
        request.session["redeemed_value"] = str(redeemed_value)
        request.session["grand_total"] = str(grand_total)

        return redirect("shop:payments", order_id=order.id)

    # ---------------------- IMAGE HANDLING (Still Available) ----------------------
    def main_image_url(prod):
        try:
            main = prod.additional_images.filter(is_main_image=True).first()
            if main and main.image:
                return main.image.url
        except:
            pass
        return prod.image.url if getattr(prod, "image", None) else "/static/images/placeholder.png"

    # Build context
    context = {
        "product": product,
        "buy_now_product": product,
        "suggested_products": suggested_qs,
        "subtotal": subtotal,
        "tax": tax,
        "shipping_cost": shipping_cost,
        "grand_total": grand_total,
        "user_info": user_info,
        "user_profile": user_profile,
        "points": user_profile.reward_points if user_profile else 0,
        "membership": user_profile.membership_tier if user_profile else "Uni Pick Basic",
        "validity": user_profile.membership_valid_until if user_profile else None,

        "main_image_url": main_image_url(product),
        "get_main_image_url": main_image_url,

        "image": product.image.url if product.image else "/static/images/placeholder.png",
    }

    return render(request, "shop/checkout.html", context)



def Aboutus(request):
    return render(request, 'shop/Aboutus.html')

def joinus(request):
    return render(request, 'shop/joinus.html')

def shipping(request):
    return render(request, 'shop/shipping.html')

def returns(request):
    return render(request, 'shop/returns.html')

def privacy(request):
    return render(request, 'shop/privacy.html')


def Footer(request):
    return render(request, 'shop/Footer.html')

def customer_reviews(request):
    return render(request, 'shop/customer_reviews.html')
import random
from django.core.mail import send_mail, BadHeaderError
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
import random, json
from .models import Order


# ------------------ SEND OTP ------------------
def send_otp(request, order_id):
    try:
        order = Order.objects.get(id=order_id)
        otp = str(random.randint(100000, 999999))
        order.otp_code = otp
        order.save()

        subject = 'Order cancellations OTP Verification'
        message = f'Your OTP for cancelling your order is: {otp}'
        from_email = settings.EMAIL_HOST_USER
        recipient_list = [order.user.email]

        # ✅ Send OTP email
        send_mail(subject, message, from_email, recipient_list)

        return JsonResponse({'success': True, 'message': 'OTP sent successfully!'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Failed to send OTP: {str(e)}'})


# ------------------ VERIFY OTP ------------------
@csrf_exempt
def verify_otp(request, order_id):
    """Verify OTP and cancel the order"""
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            otp = data.get("otp")
            reason = data.get("reason", "")

            # ✅ Get order
            order = Order.objects.get(id=order_id)

            if not order.otp_code:
                return JsonResponse({"valid": False, "error": "No OTP found for this order"})

            # ✅ Compare OTP
            if str(otp).strip() == str(order.otp_code).strip():
                order.status = "Cancelled"
                order.cancellation_reason = reason
                order.otp_code = None  # clear OTP after success
                order.save()

                return JsonResponse({"valid": True, "message": "Order cancelled successfully"})
            else:
                return JsonResponse({"valid": False, "error": "Invalid OTP"})

        except Exception as e:
            return JsonResponse({"valid": False, "error": str(e)})

    return JsonResponse({"valid": False, "error": "Invalid request method"})


from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
import base64

def send_delivery_otp(request, order_id):
    import random
    if request.method == 'POST':
        email = json.loads(request.body).get('email')
        otp = random.randint(100000, 999999)
        request.session['delivery_otp'] = str(otp)
        send_mail(
            subject='Delivery Confirmation OTP',
            message=f'Your delivery OTP is {otp}',
            from_email='noreply@unipick.com',
            recipient_list=[email],
        )
        return JsonResponse({'sent': True})
    return JsonResponse({'sent': False})
def verify_delivery(request, order_id):
    import sys, traceback
    print("🔍 VERIFY DELIVERY CALLED", order_id)

    try:
        if request.method == 'POST':
            data = json.loads(request.body)
            print("DATA RECEIVED:", data)
            otp = data.get('otp')
            image_data = data.get('image')
            stored_otp = request.session.get('delivery_otp')
            print("OTP:", otp, "STORED:", stored_otp)

            if otp == stored_otp:
                img_str = image_data.split(',')[1]
                img_bytes = base64.b64decode(img_str)
                import os
                os.makedirs('media/delivery_proof', exist_ok=True)
                file_path = f'media/delivery_proof/order_{order_id}.png'
                with open(file_path, 'wb') as f:
                    f.write(img_bytes)

                order = Order.objects.get(id=order_id)
                order.status = 'Delivered'
                order.delivery_photo = file_path
                order.save()
                print("✅ Delivery verified successfully")
                return JsonResponse({'success': True})
            else:
                print("❌ OTP mismatch")
                return JsonResponse({'success': False})
    except Exception as e:
        print("💥 VERIFY ERROR:", e)
        traceback.print_exc(file=sys.stdout)
        return JsonResponse({'success': False, 'error': str(e)})
    
from .models import Order
from .utils import notify_rider

def assign_order_to_rider(order_id, rider):
    """
    Assigns an order to a rider and sends them a real-time notification.
    """
    order = Order.objects.get(id=order_id)
    order.assigned_rider = rider
    order.status = 'Assigned'
    order.save()

    # Real-time notification
    notify_rider(rider.id, f"🆕 New delivery assigned: Order #{order.id}")

def mark_delivery_failed(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    rider = order.assigned_rider

    if order.status not in ["Delivered", "Cancelled"]:
        order.delivery_attempts += 1

        if order.delivery_attempts >= 3:
            order.status = "Cancelled"
            order.save()
            notify_rider(rider.id, f"❌ Order #{order.id} cancelled after 3 failed delivery attempts.")
            # send email to customer
        else:
            order.save()
            notify_rider(rider.id, f"⚠️ Delivery attempt {order.delivery_attempts} failed for Order #{order.id}. Try again.")
            # send email to customer

    return redirect("shop:rider_dashboard")


# shop/views.py
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from .models import Order, CustomerNotification
from .utils import notify_customer

def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    if order.status == "Processing":
        message = f"🕒 Your order #{order.id} is being processed."
    elif order.status == "Assigned":
        message = f"🚴 Your order #{order.id} has been assigned to a rider."
    elif order.status == "Picked":
        rider = getattr(order, "assigned_rider", None)
        if rider:
            message = (
                f"📦 Your order #{order.id} has been picked by {rider.first_name} {rider.last_name}.\n"
                f"📞 {rider.personal_phone} | 🚘 {rider.vehicle_number}"
            )
        else:
            message = f"📦 Your order #{order.id} has been picked by our rider."
    elif order.status == "Delivered":
        message = f"🎉 Congratulations! Your order #{order.id} has been delivered successfully."
    elif order.status == "Cancelled":
        reason = order.cancelled_reason or "Customer request."
        message = f"❌ Your order #{order.id} has been cancelled.\nReason: {reason}"
    else:
        message = f"ℹ️ Order #{order.id} status updated: {order.status}"

    # store notification record if you want
    try:
        CustomerNotification.objects.create(user=order.user, message=message)
    except Exception:
        pass

    notify_customer(order.id, message)
    return JsonResponse({"status": "success", "message": message})

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import os
import io
from decimal import Decimal
from .models import Order


def generate_invoice(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    # Create PDF response
    buffer = io.BytesIO()
    pdf = SimpleDocTemplate(buffer, pagesize=A4, topMargin=15)
    elements = []
    styles = getSampleStyleSheet()

    # ================================
    # HEADER (Logo, Company Name, Address, Contact)
    # ================================
    try:
        logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'LogoUni.png')
        logo = Image(logo_path, width=80, height=80)
    except Exception:
        logo = ""

    # --- Styles ---
    company_title_style = ParagraphStyle(
        name="CompanyTitle",
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        fontSize=26,
        textColor=colors.orange,
        leading=26,
        spaceAfter=0  # No gap after title
    )

    address_style = ParagraphStyle(
        name="CompanyAddress",
        alignment=TA_CENTER,
        fontName="Helvetica",
        fontSize=11,
        leading=13,
        textColor=colors.orange,
        spaceBefore=2,
        spaceAfter=2  # No space between lines
        
    )

    contact_style = ParagraphStyle(
        name="ContactRight",
        alignment=TA_RIGHT,
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        textColor=colors.black,
    )

    # --- Content ---
    company_title = Paragraph("<b>UNI PICK PVT. LTD.</b>", company_title_style)
    company_address = Paragraph("Nakhipot-26, Shivachowk, Lalitpur, Lalitpur", address_style)
    contact_info = Paragraph(
        "<b>Phone :-</b> 977-9746663366<br/>"
        "<b>Email :-</b> unipicknp@gmail.com<br/>"
        "<b>Website :-</b> www.unipick.com.np",
        contact_style
    )

    # Combine title and address (center column)
    center_content = [company_title, company_address]

    # Arrange header: Logo | (Title + Address) | Contact Info
    header_table = Table([[logo, center_content, contact_info]], colWidths=[90, 300, 150])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 5))

    # ================================
    # LINE BELOW HEADER
    # ================================
    line = Table([[""]], colWidths=[540])
    line.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.pink),
        ('LINEBELOW', (0, 0), (-1, -1), 1.5, colors.pink),
    ]))
    elements.append(line)
    elements.append(Spacer(1, 10))

    # ================================
    # STAMP (Center)
    # ================================
    try:
        stamp_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'LogoUni.png')
        stamp = Image(stamp_path, width=100, height=100)
        stamp.hAlign = 'CENTER'
        elements.append(stamp)
    except Exception:
        elements.append(Spacer(1, 80))  # Placeholder if missing

    elements.append(Spacer(1, 10))

    # ================================
    # INVOICE TITLE
    # ================================
    title = Paragraph("<b><font size=14>INVOICE</font></b>", styles["Title"])
    elements.append(title)
    elements.append(Spacer(1, 10))

    # ================================
    # SELLER & BUYER DETAILS
    # ================================
    seller_details = Paragraph("""
        <b>Seller Details:</b><br/>
        UNI PICK PVT. LTD.<br/>
        Nakhipot-14, Shivachowk, Lalitpur, Nepal<br/>
        <b>PAN No:</b> 603265245
    """, styles["Normal"])

    buyer_details = Paragraph(f"""
        <b>Buyer Details:</b><br/>
        Name: {order.user.get_full_name() or order.user.username}<br/>
        Phone: {getattr(order.user, 'phone', 'N/A')}<br/>
        Email: {order.user.email}<br/>
        Address: {order.shipping_address}
    """, styles["Normal"])

    info_table = Table([[seller_details, buyer_details]], colWidths=[270, 270])
    info_table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    elements.append(info_table)
    elements.append(Spacer(1, 10))

    # ================================
    # ORDER INFO
    # ================================
    order_info = Paragraph(f"""
        <b>Order No:</b> {order.id}<br/>
        <b>Order Date:</b> {order.created_at.strftime('%d-%m-%Y')}<br/>
        <b>Invoice No:</b> INV-{order.id:05d}<br/>
        <b>Invoice Date:</b> {order.delivered_time.strftime('%d-%m-%Y') if order.delivered_time else 'N/A'}<br/>
        <b>Payment Method:</b> {order.get_payment_method_display()}
    """, styles["Normal"])
    elements.append(order_info)
    elements.append(Spacer(1, 10))

    # ================================
    # PRODUCT TABLE
    # ================================
    data = [["S.No", "Description", "Unit Price", "Tax Rate", "Tax Amt", "Total Amt"]]
    subtotal = Decimal('0.00')
    tax_rate = Decimal('0.13')

    for i, item in enumerate(order.items.all(), start=1):
        net_amount = item.get_total_price()
        tax_amount = net_amount * tax_rate
        total_amount = net_amount + tax_amount
        subtotal += total_amount

        data.append([
            str(i),
            item.product.name,
            f"₹{item.price}",
            "13% VAT",
            f"₹{tax_amount:.2f}",
            f"₹{total_amount:.2f}"
        ])

    if order.shipping_cost:
        data.append(["", "Shipping Charges", "", "", "", f"₹{order.shipping_cost}"])
        subtotal += order.shipping_cost
    if order.payment_method == 'cod':
        data.append(["", "COD Handling Charge", "", "", "", "₹10.00"])
        subtotal += Decimal('10.00')

    data.append(["", "", "", "", "Total", f"₹{subtotal:.2f}"])

    t = Table(data, colWidths=[40, 200, 80, 70, 80, 80])
    t.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.8, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 20))

    # ================================
    # FOOTER (Payment + Signature)
    # ================================
    payment_note = Paragraph(f"""
        <b>Mode of Payment:</b> {order.get_payment_method_display()}<br/>
        Amount in Words: <b>{int(subtotal)} only</b>
    """, styles["Normal"])
    elements.append(payment_note)
    elements.append(Spacer(1, 20))

    signature_note = Paragraph("""
        <b>For UNI PICK PVT. LTD.</b><br/><br/><br/>
        _________________________<br/>
        Authorized Signatory
    """, styles["Normal"])
    elements.append(signature_note)

    # Build PDF
    pdf.build(elements)
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')

from django.shortcuts import render
from .models import Order
from django.shortcuts import render
from .models import Order
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Order

@login_required
def support_help(request):
    user = request.user
    orders = Order.objects.filter(
        user=user,
        status__in=["Delivered", "Cancelled"]
    ).order_by("-updated_at")

    return render(request, "shop/help.html", {"orders": orders})



# ------------------------------------------
# 🚫 Cancel Order
# ------------------------------------------
@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status in ["Pending", "Processing"]:
        order.status = "Cancelled"
        order.cancelled_time = timezone.now()
        order.save()
        messages.success(request, f"Order #{order.id} cancelled successfully.")
    else:
        messages.error(request, "You cannot cancel this order anymore.")
    return redirect("shop:orderdetails", order_id=order.id)

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Order, Refund, OrderItem

def return_request(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    reason = request.GET.get("reason", "No reason provided")

    # ✅ Update order status
    order.status = "Return Requested"
    order.save()

    # ✅ Calculate totals dynamically from items
    order_items = OrderItem.objects.filter(order=order)
    total_amount = sum(float(item.price) * item.quantity for item in order_items)
    shipping_cost = float(order.shipping_cost or 0)
    cod_charge = 10.0 if order.payment_method.lower() == "cod" else 0.0
    refundable_amount = total_amount - shipping_cost - cod_charge
    refundable_amount = max(refundable_amount, 0)

    # ✅ Create or update Refund record
    refund, created = Refund.objects.get_or_create(
        order=order,
        user=request.user,
        defaults={
            "reason": reason,
            "status": "REFUND_REQUESTED",
            "refund_amount": refundable_amount,
        },
    )

    if created:
        messages.success(request, "Your return request has been submitted successfully.")
    else:
        messages.info(request, "A refund/return request for this order already exists.")

    # ✅ Fetch refund records to show in template
    refunds = Refund.objects.filter(user=request.user).order_by("-request_date")

    context = {
        "order": order,
        "refunds": refunds,
        "total_amount": total_amount,
        "shipping_cost": shipping_cost,
        "cod_charge": cod_charge,
        "refundable_amount": refundable_amount,
    }

    return render(request, "shop/refund.html", context)


from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from .models import Order

@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status in ["Pending", "Processing"]:
        order.status = "Cancelled"
        order.save()
        messages.success(request, "Your order has been cancelled successfully.")
    else:
        messages.error(request, "You can’t cancel this order now.")
    return redirect('shop:order_details', order_id=order.id)

from django.http import JsonResponse
import json
import json
from decimal import Decimal
from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Order, Refund, Wallet  # Adjust paths to your app models


@login_required
def return_order(request, order_id):
    """
    Handles return request submission — creates a Refund entry,
    initializes status flow and handles UniPick return method.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)

    if request.method == "POST":
        try:
            data = json.loads(request.body.decode("utf-8"))
        except json.JSONDecodeError:
            return JsonResponse({"message": "Invalid JSON payload."}, status=400)

        reason = data.get("reason", "").strip()
        return_method = data.get("return_method", "UniPick Cash")  # Default method
        total_amount = Decimal(order.total_price or 0)
        shipping_cost = Decimal(order.shipping_cost or 0)
        cod_charge = Decimal(10.0 if order.payment_method.lower() == "cod" else 0.0)
        refundable_amount = max(total_amount - shipping_cost - cod_charge, Decimal(0))

        if order.status != "Delivered":
            return JsonResponse({"message": "Return is available only for delivered orders."})

        # ✅ Prevent duplicate refund request
        if Refund.objects.filter(order=order, user=request.user).exists():
            return JsonResponse({"message": "Return request already submitted for this order."})

        with transaction.atomic():
            # 🧾 Create Refund record
            refund = Refund.objects.create(
                user=request.user,
                order=order,
                reason=reason or "No reason provided",
                refund_amount=refundable_amount,
                return_method=return_method,
                request_type="Refund",
                status="RETURN_PROCESSING",
            )

            # 🔄 Update order status
            order.status = "Return Requested"
            order.return_reason = reason
            order.save(update_fields=["status", "return_reason"])

        return JsonResponse({
            "message": "Return request submitted successfully!",
            "refund_id": refund.id,
            "refund_amount": float(refundable_amount),
            "return_method": return_method,
            "status": refund.status,
        })

    return JsonResponse({"message": "Invalid request."}, status=400)



@login_required
def replace_order(request, order_id):
    """
    Handles replacement request and initializes a Refund (Replacement) flow.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)

    if order.status != "Delivered":
        messages.error(request, "Replacement is only available for delivered orders.")
        return redirect('shop:order_details', order_id=order.id)

    # ✅ Prevent duplicate replacement request
    if Refund.objects.filter(order=order, user=request.user, request_type="Replacement").exists():
        messages.warning(request, "Replacement request already exists for this order.")
        return redirect('shop:order_details', order_id=order.id)

    total_amount = Decimal(order.total_price or 0)

    with transaction.atomic():
        # 🧾 Create replacement flow entry
        Refund.objects.create(
            user=request.user,
            order=order,
            reason="Replacement requested",
            refund_amount=Decimal(0),  # no refund in replacement
            return_method="Replacement",
            request_type="Replacement",
            status="REPLACEMENT_PROCESSING",
        )

        order.status = "Replacement Requested"
        order.save(update_fields=["status"])

    messages.success(request, "Replacement request submitted successfully.")
    return redirect('shop:order_details', order_id=order.id)


# ------------------------------------------
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse
from .models import Order, OrderItem, Review, RiderReview
from django.views.decorators.http import require_POST

@login_required
def product_review(request, order_id):
    """
    Renders the combined product & rider review popup for delivered orders.
    Only shows products not already reviewed by this user.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # ✅ Only allow review for delivered orders
    if order.status != "Delivered":
        messages.warning(request, "You can only review delivered orders.")
        return redirect("shop:order_details", order_id=order.id)

    # ✅ Get all items for this order
    order_items = order.items.all()

    # ✅ Mark whether each product is already reviewed
    for item in order_items:
        item.already_reviewed = Review.objects.filter(
            order_item=item, user=request.user
        ).exists()

    # ✅ Include only unreviewed products for dropdown
    unreviewed_items = [item for item in order_items if not item.already_reviewed]

    # ✅ Render the template with correct items
    return render(request, "shop/order_details.html", {
        "order": order,
        "order_items": unreviewed_items,
    })


# ------------------------------------------
# ⭐ Submit Rider Review (Individual)
# ------------------------------------------
@login_required
def rider_review(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    if request.method == "POST":
        rating = int(request.POST.get("rating", 5))
        review_text = request.POST.get("review", "")
        RiderReview.objects.create(
            user=request.user,
            order=order,
            rider_name=getattr(order, "rider_name", None),
            rating=rating,
            review=review_text,
        )
        messages.success(request, "Thank you for reviewing your delivery hero!")
        return redirect("shop:order_details", order_id=order.id)

    return redirect("shop:order_details", order_id=order.id)


# ------------------------------------------
# ❌ Cancel Order
# ------------------------------------------
@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status in ["Pending", "Processing"]:
        order.status = "Cancelled"
        order.save()
        messages.success(request, "Your order has been cancelled successfully.")
    else:
        messages.error(request, "You can’t cancel this order now.")
    return redirect("shop:order_details", order_id=order.id)

@require_POST
@login_required
def submit_combined_review(request, order_id):
    try:
        order = get_object_or_404(Order, id=order_id, user=request.user)
        order_item_id = request.POST.get("order_item_id")

        if not order_item_id:
            return JsonResponse({"ok": False, "error": "Missing order_item_id"}, status=400)

        order_item = get_object_or_404(OrderItem, id=order_item_id, order=order)

        product_rating = request.POST.get("product_rating")
        review_text = request.POST.get("review_text", "").strip()
        rider_rating = request.POST.get("rider_rating")
        rider_review_text = request.POST.get("rider_review", "").strip()

        # ⭐ PRODUCT REVIEW
        product_created = False
        if not Review.objects.filter(order_item=order_item, user=request.user).exists():
            Review.objects.create(
                user=request.user,
                order_item=order_item,
                product=order_item.product,
                rating=int(product_rating or 5),
                review_text=review_text or None,
            )
            product_created = True

        # ⭐ RIDER REVIEW
        rider_created = False
        assigned_rider = getattr(order, "assigned_rider", None)

        if assigned_rider and not RiderReview.objects.filter(order=order, user=request.user).exists():
            if rider_rating or rider_review_text:
                RiderReview.objects.create(
                    user=request.user,
                    order=order,
                    rating=int(rider_rating or 5),
                    review=rider_review_text or "",   # 👈 FIXED
                )
                rider_created = True

        # ⭐ Check if everything reviewed
        all_items_reviewed = all(
            Review.objects.filter(order_item=item, user=request.user).exists()
            for item in order.items.all()
        )
        rider_reviewed = RiderReview.objects.filter(order=order, user=request.user).exists()

        if all_items_reviewed and rider_reviewed:
            order.is_reviewed = True
            order.save(update_fields=["is_reviewed"])

        return JsonResponse({
            "ok": True,
            "created_product": product_created,
            "created_rider": rider_created,
        })

    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=500)



@login_required
def request_replacement(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    selected_items = request.GET.getlist("items")
    reason = request.GET.get("reason", "")
    message = ""

    if request.method == "POST":
        reason = request.POST.get("reason")
        selected_items = request.POST.getlist("items")

        if reason and selected_items:
            for item_id in selected_items:
                try:
                    item = OrderItem.objects.get(id=item_id, order=order)
                    ReplacementRequest.objects.create(
                        order=order,
                        product=item.product,
                        user=request.user,
                        reason=reason,
                        status="Pending"
                    )
                except OrderItem.DoesNotExist:
                    continue

            messages.success(request, "🔄 Replacement request submitted successfully!")
            return redirect("shop:refund", order_id=order.id)
        else:
            message = "⚠️ Please select at least one item and provide a replacement reason."

    return render(request, "shop/refund.html", {
        "order": order,
        "selected_items": selected_items,
        "reason": reason,
        "message": message,
        "request_type": "replacement",
    })
    
# shop/views.py
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt  # used cautiously
from django.contrib.auth.decorators import login_required
import json

from .models import Product, Cart  # adjust if your Cart path differs

# If you already have suggested_products view, keep it.
from django.http import JsonResponse
from .models import Product, Cart

def suggested_products_api(request, product_id=None):
    """
    Returns JSON:
      { products: [ {id, name, price, image}, ... ] }

    If product_id is provided -> show suggestions for that single product.
    If not -> combine suggestions for ALL products in user's cart.
    """
    from .utils import get_suggested_products

    user = request.user if request.user.is_authenticated else None
    suggested_ids = set()

    # Case 1 — specific product
    if product_id:
        product = Product.objects.filter(id=product_id).first()
        if product:
            for p in get_suggested_products(product, limit=4):
                if p.id != product.id:
                    suggested_ids.add(p.id)

    # Case 2 — all products in user's cart
    else:
        from .models import CartItem
        if user:
            cart_items = CartItem.objects.filter(cart__user=user)
        else:
            cart_items = CartItem.objects.filter(cart__user__isnull=True)

        for item in cart_items:
            product_obj = item.product
            if not product_obj:
                continue

            suggestions = get_suggested_products(product_obj, limit=3)
            for p in suggestions:
                if p.id != product_obj.id:
                    suggested_ids.add(p.id)

    # ✅ Fetch all suggested products in one query
    products = Product.objects.filter(id__in=suggested_ids)

    data = [
        {
            "id": p.id,
            "name": p.name,
            "price": str(p.price),
            "image": p.image.url if getattr(p, "image", None) else "/static/images/placeholder.png",
        }
        for p in products
    ]

    return JsonResponse({"products": data})



@require_POST
def add_to_cart_bulk(request):
    """
    Expects JSON POST: { "product_ids": [1,2,3] }
    Adds 1 quantity of each product to the user's cart.
    NOTE: This implementation assumes your Cart model has fields: user (nullable), product (FK), quantity (int).
    If your Cart model is different, adapt accordingly.
    """
    if request.content_type != "application/json":
        return HttpResponseBadRequest("Expected application/json")

    try:
        data = json.loads(request.body)
    except Exception:
        return HttpResponseBadRequest("Invalid JSON")

    product_ids = data.get("product_ids", [])
    if not isinstance(product_ids, list) or not product_ids:
        return JsonResponse({"added": 0})

    added = 0
    user = request.user if request.user.is_authenticated else None

    for pid in product_ids:
        try:
            pid_int = int(pid)
        except Exception:
            continue
        p = Product.objects.filter(id=pid_int).first()
        if not p:
            continue

        # Create or update cart entry. Adjust if your Cart model differs.
        # Common pattern: if user-specific:
        if user:
            # try to find existing cart item for this user+product
            cart_qs = Cart.objects.filter(user=user, product=p)
            if cart_qs.exists():
                item = cart_qs.first()
                item.quantity = (getattr(item, "quantity", 0) or 0) + 1
                item.save()
            else:
                Cart.objects.create(user=user, product=p, quantity=1)
            added += 1
        else:
            # Guest: if your Cart model accepts null user, create with user=None
            # If your Cart model uses session keys instead, change implementation accordingly.
            try:
                cart_qs = Cart.objects.filter(user__isnull=True, product=p)
                if cart_qs.exists():
                    item = cart_qs.first()
                    item.quantity = (getattr(item, "quantity", 0) or 0) + 1
                    item.save()
                else:
                    Cart.objects.create(user=None, product=p, quantity=1)
                added += 1
            except Exception:
                # If your Cart model does not allow user nulls, adjust to use session-based cart.
                continue

    return JsonResponse({"status": "ok", "added": added})


from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import Product, Cart, CartItem

@login_required
@csrf_exempt
def add_to_cart_api(request):
    if request.method == "POST":
        product_id = request.POST.get("product_id")

        if not product_id:
            return JsonResponse({"success": False, "error": "Missing product_id"}, status=400)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return JsonResponse({"success": False, "error": "Product not found"}, status=404)

        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(cart=cart, product=product)

        if not created:
            item.quantity += 1
            item.save()

        # Update totals
        cart.total_price = sum(i.product.price * i.quantity for i in cart.items.all())
        cart.delivery_fee = sum((i.product.shipping_cost or 0) for i in cart.items.all())
        cart.grand_total = cart.total_price + cart.delivery_fee
        cart.save()

        return JsonResponse({"success": True, "product": product.name})

    return JsonResponse({"success": False, "error": "Invalid method"}, status=405)

# in shop/views.py
from django.http import JsonResponse
from .models import Cart, Product

def cart_status(request):
    items = Cart.objects.filter(user=request.user)
    return JsonResponse({"count": items.count(), "items": [i.product.name for i in items]})


# shop/views.py
from django.http import JsonResponse
from .models import Product
from django.db.models import Count

def dynamic_suggestions_api(request):
    """Return mixed data: most viewed, most added, or random promo banners."""
    suggestion_type = request.GET.get("type", "auto")

    # Logic to get top products
    most_viewed = Product.objects.order_by("-views")[:4]
    most_added = Product.objects.order_by("-added_count")[:4]
    random_items = Product.objects.order_by("?")[:4]

    data = {
        "most_viewed": [
            {"id": p.id, "name": p.name, "price": str(p.price),
             "image": p.image.url if p.image else "/static/images/placeholder.png"}
            for p in most_viewed
        ],
        "most_added": [
            {"id": p.id, "name": p.name, "price": str(p.price),
             "image": p.image.url if p.image else "/static/images/placeholder.png"}
            for p in most_added
        ],
        "random": [
            {"id": p.id, "name": p.name, "price": str(p.price),
             "image": p.image.url if p.image else "/static/images/placeholder.png"}
            for p in random_items
        ],
        "ads": [
            {"headline": "💎 Shop with UniPick!", "sub": "Grab special festive offers now"},
            {"headline": "🛍️ Product you may like", "sub": "Explore beauty, jewelry & more"},
            {"headline": "🎁 Salary credited?", "sub": "Time to treat yourself on UniPick"},
            {"headline": "🔥 Trending Now!", "sub": "People can’t stop buying these!"},
        ],
    }

    return JsonResponse(data)


from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.db import transaction
from .models import Order, Wallet, OrderItem
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.db import transaction
from .models import Order, Wallet, OrderItem, Refund

@login_required
def refund_unipick_cash(request, order_id):
    """
    When user requests refund to UniPick Cash:
    - Create Refund record with status REFUND_REQUESTED
    - Do NOT credit wallet yet. Rider/staff will verify and then call verify_refund.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)

    order_items = (
        OrderItem.objects.filter(order=order)
        .select_related("product")
        .only("price", "quantity", "product__name", "product__image")
    )

    total_amount = sum(Decimal(item.price) * item.quantity for item in order_items)
    shipping_cost = Decimal(order.shipping_cost or 0)
    cod_charge = Decimal(10.0 if order.payment_method.lower() == "cod" else 0.0)
    refundable_amount = max(total_amount - shipping_cost - cod_charge, Decimal(0))

    product_data = [
        {
            "name": item.product.name,
            "quantity": item.quantity,
            "price": item.price,
            "image_url": item.product.image.url if item.product.image else "",
        }
        for item in order_items
    ]

    if request.method == "POST":
        with transaction.atomic():
            # create refund if not exists (prevent duplicates)
            refund_obj, created = Refund.objects.get_or_create(
                order=order,
                user=request.user,
                defaults={
                    "reason": "Requested refund to UniPick Cash",
                    "refund_amount": refundable_amount,
                    "status": "REFUND_REQUESTED",
                    "request_type": "Refund",
                },
            )

            if not created:
                # update amount/reason if needed but DO NOT credit wallet
                refund_obj.refund_amount = refundable_amount
                refund_obj.reason = "Updated refund request to UniPick Cash"
                refund_obj.status = "REFUND_REQUESTED"
                refund_obj.save(update_fields=["refund_amount", "reason", "status"])

            # update order to indicate return requested
            order.status = "Return Requested"
            order.save(update_fields=["status"])

        messages.info(request, "✅ Refund request created. Item will be verified by the rider.")
        # Redirect back to refund page or order details
        return redirect("shop:refund")  # or "shop:account" depending on UX

    return render(request, "shop/refund.html", {
        "order": order,
        "products": product_data,
        "total_amount": total_amount,
        "shipping_cost": shipping_cost,
        "cod_charge": cod_charge,
        "refundable_amount": refundable_amount,
        "refunds": Refund.objects.filter(user=request.user).order_by("-request_date"),
        "request_type": "Refund",
    })





from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
import json
from .models import Refund  # adjust import if Refund is in another app


@csrf_exempt
@login_required
def update_refund_status(request, refund_id):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
        new_status_label = data.get("status")

        # 🧭 Map the human-readable label → database constant
        status_map = {
            # RETURN / REFUND FLOW
            "Picked": "PICKED",
            "On the Way": "ON_THE_WAY",
            "Return Product Verified": "RETURN_PRODUCT_VERIFIED",
            "Drop to Warehouse": "DROP_TO_WAREHOUSE",
            "Refunded": "REFUNDED",

            # REPLACEMENT FLOW
            "Replaced Product Collected": "REPLACED_PRODUCT_COLLECTED",
            "Replaced — On The Way": "REPLACED_ON_THE_WAY",
            "Replaced Product Verified": "REPLACED_PRODUCT_VERIFIED",
            "Product Replaced": "PRODUCT_REPLACED",
            "On The Way to Warehouse": "REPLACED_ON_THE_WAY_WAREHOUSE",
            "Replaced Product Drop to Warehouse": "REPLACED_DROP_TO_WAREHOUSE",
        }

        new_status = status_map.get(new_status_label)
        if not new_status:
            return JsonResponse({
                "success": False,
                "error": f"Invalid status '{new_status_label}'"
            })

        refund = Refund.objects.get(id=refund_id)
        refund.status = new_status
        refund.save()

        # 🪄 Optional: also sync status in related order if needed
        # order = refund.order
        # order.status = new_status
        # order.save(update_fields=["status"])

        return JsonResponse({"success": True})

    except Refund.DoesNotExist:
        return JsonResponse({"success": False, "error": "Refund not found"})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})



from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.mail import send_mail
import random, json
from .models import Refund  # or your correct model

@csrf_exempt
def send_refund_otp(request, refund_id):
    try:
        refund = Refund.objects.get(id=refund_id)
    except Refund.DoesNotExist:
        return JsonResponse({"success": False, "message": "Refund not found."}, status=404)

    otp = random.randint(100000, 999999)
    refund.otp_code = otp
    refund.save()

    send_mail(
        subject="OTP Verification for Return/Replacement",
        message=f"Hello {refund.user.username},\nYour OTP for verification is: {otp}\nShare this OTP with your delivery agent.",
        from_email="noreply@yourdomain.com",
        recipient_list=[refund.user.email],
        fail_silently=False,
    )

    return JsonResponse({"success": True, "message": "✅ OTP sent to user's email."})


@csrf_exempt
def verify_refund_otp(request, refund_id):
    data = json.loads(request.body)
    otp_entered = str(data.get("otp"))

    try:
        refund = Refund.objects.get(id=refund_id)
    except Refund.DoesNotExist:
        return JsonResponse({"success": False, "message": "Refund not found."}, status=404)

    if str(refund.otp_code) == otp_entered:
        if refund.request_type == "Refund":
            refund.status = "Picked"
        elif refund.request_type == "Replacement":
            refund.status = "Replaced Product Collected"

        refund.otp_code = None
        refund.save()
        return JsonResponse({"success": True, "message": "OTP verified successfully."})

    return JsonResponse({"success": False, "message": "Invalid OTP. Please try again."})





# shop/views.py (import at top)
import json
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.conf import settings

from .fcm import subscribe_tokens_to_topic, send_to_topic

# Subscribe a browser token to default topic (no DB)
@csrf_exempt
@login_required
@require_POST
def fcm_subscribe(request):
    """
    Accepts JSON { "token": "...", "topic": "all_users" } from client.
    Does not persist token to DB (optional), simply subscribes token to topic.
    """
    try:
        payload = json.loads(request.body.decode("utf-8"))
        token = payload.get("token")
        topic = payload.get("topic", "all_users")
        if not token:
            return JsonResponse({"ok": False, "error": "token missing"}, status=400)

        resp = subscribe_tokens_to_topic([token], topic)
        return JsonResponse({"ok": True, "subscribed": resp.success_count if resp else 0})
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=500)


@login_required
def fcm_send_test(request):
    """Admin-only quick test to send a notification to the default topic"""
    if not request.user.is_staff:
        return HttpResponseForbidden("Admins only")
    title = request.GET.get("title", "UniPick Test")
    body = request.GET.get("body", "Test notification")
    topic = request.GET.get("topic", settings.FCM_DEFAULT_TOPIC)
    try:
        result = send_to_topic(topic, title, body)
        return JsonResponse({"ok": True, "result": result})
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=500)


@login_required
def fcm_send_topic(request):
    """Admin page to send custom topic message (POST or GET)."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Admins only")

    title = request.POST.get("title") or request.GET.get("title")
    body = request.POST.get("body") or request.GET.get("body")
    topic = request.POST.get("topic") or request.GET.get("topic") or settings.FCM_DEFAULT_TOPIC
    if not title or not body:
        return JsonResponse({"ok": False, "error": "title & body required"}, status=400)
    try:
        resp = send_to_topic(topic, title, body, data={"url": request.POST.get("url", "/")})
        return JsonResponse({"ok": True, "response": resp})
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=500)


def notifications(request):
    return render(request, "shop/notifications.html")


from django.http import JsonResponse
from django.db.models import Q
from .models import Product, ProductImage, SearchTerm

def api_search(request):
    query = request.GET.get("q", "").strip()

    # 🔥 Log search terms (only if length ≥ 2)
    if len(query) >= 2:
        term_obj, created = SearchTerm.objects.get_or_create(term=query)
        if not created:
            term_obj.count += 1
            term_obj.save()

    if len(query) < 2:
        return JsonResponse([], safe=False)

    # Product filtering
    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(description__icontains=query) |
        Q(category__name__icontains=query)
    )

    results = []

    for p in products:
        # Prefer main image
        main_img = p.additional_images.filter(is_main_image=True).first()

        if not main_img:
            main_img = p.additional_images.first()

        if main_img:
            image_url = main_img.image.url
        elif p.image:
            image_url = p.image.url
        else:
            image_url = ""

        results.append({
            "title": p.name,
            "subtitle": p.category.name if p.category else "",
            "image": image_url,
            "url": f"/product/{p.id}/",
        })

    return JsonResponse(results, safe=False)
def product_details_page(request, product_id):
    try:
        product = Product.objects.get(id=product_id)

        # Reviews
        reviews = product.reviews.all()
        reviews_data = [{
            'user': r.user.username,
            'rating': r.rating,
            'review_text': r.review_text,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for r in reviews]

        context = {
            'product': product,   # ✅ REQUIRED FIX

            'name': product.name,
            'image': product.image.url if product.image else '/media/product_images/default_image.jpg',
            'description': product.description or 'No description available.',
            'price': product.price,
            'old_price': product.old_price if product.old_price else 'N/A',
            'ratings': product.get_average_rating(),
            'reviews': reviews_data,
            'images': [product.image.url] if product.image else [],
            'additional_images': [img.image.url for img in product.additional_images.all()],
            'return_policy': product.return_policy or 'No return policy available.',
            'warranty': product.warranty or 'No warranty available.',
            'delivery_time': product.delivery_time,
            'shipping_cost': product.shipping_cost,
            'manufacturing_date': product.manufacturing_date.strftime('%Y-%m-%d') if product.manufacturing_date else 'N/A',
            'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'N/A',

            'product_id': product.id,
            'stock': product.stock,
        }

        return render(request, "shop/product_details.html", context)

    except Product.DoesNotExist:
        return HttpResponse("Product not found", status=404)


    except Product.DoesNotExist:
        return HttpResponse("Product not found", status=404)

from django.http import JsonResponse
from django.db.models import Q
from .models import Product

def category_live_search(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category")

    if len(query) < 2:
        return JsonResponse([], safe=False)

    products = Product.objects.filter(
        category_id=category_id,
        name__icontains=query
    )

    results = [{
        "id": p.id,
        "name": p.name,
        "price": float(p.price),
        "image": p.image.url if p.image else ""
    } for p in products]

    return JsonResponse(results, safe=False)




from django.http import JsonResponse
from .models import AdminNotification, Order
from django.utils import timezone
from django.db.models import Q

def get_admin_notifications(request):
    notifs = AdminNotification.objects.order_by("-created_at")[:30]
    return JsonResponse([
        {
            "title": n.title,
            "message": n.message,
            "created_at": n.created_at.strftime("%Y-%m-%d %H:%M")
        }
        for n in notifs
    ], safe=False)


def get_admin_stats(request):
    today = timezone.now().date()

    today_orders = Order.objects.filter(created_at__date=today).count()
    assigned_today = Order.objects.filter(status="Assigned", created_at__date=today).count()
    not_assigned = Order.objects.filter(status="Pending").count()
    pending = Order.objects.filter(status="Picked").count()
    total_assigned = Order.objects.filter(status="Assigned").count()

    return JsonResponse({
        "today_orders": today_orders,
        "assigned_today": assigned_today,
        "not_assigned": not_assigned,
        "pending": pending,
        "total_assigned": total_assigned,
    })
    
    
    
from django.http import JsonResponse
from django.db.models import Count, Avg, Q
from django.utils.timezone import now
from .models import Rider, Order, Review


# -------------------------
# 2. Rider Stats
# -------------------------
def get_rider_stats(request):
    # Total riders
    total = Rider.objects.count()

    # Active = approved riders (you don't have is_active field)
    active = Rider.objects.filter(approved=True).count()

    # Riders having delayed deliveries (expected_delivery < now)
    delayed = (
        Rider.objects.filter(
            orders__status="Assigned",
            orders__expected_delivery__lt=now()
        )
        .distinct()
        .count()
    )

    # Completed deliveries count
    completed = Order.objects.filter(status="Delivered").count()

    # Top-rated rider
    top = (
        Review.objects
        .values("product__id", "user__id", "order_item__order__assigned_rider__id",
                "order_item__order__assigned_rider__first_name",
                "order_item__order__assigned_rider__last_name")
        .annotate(avg_rating=Avg("rating"))
        .order_by("-avg_rating")
        .first()
    )

    if top:
        first = top["order_item__order__assigned_rider__first_name"] or ""
        last = top["order_item__order__assigned_rider__last_name"] or ""
        top_rider_name = f"{first} {last}".strip()
    else:
        top_rider_name = "—"

    return JsonResponse({
        "total": total,
        "active": active,
        "delayed": delayed,
        "completed": completed,
        "top_rider": top_rider_name
    })



# -------------------------
# 3. Low Stock Products
# -------------------------
def get_low_stock(request):
    products = Product.objects.filter(stock__lt=5)

    data = [
        {"name": p.name, "stock": p.stock}
        for p in products
    ]

    return JsonResponse(data, safe=False)


# -------------------------
# 4. Cancellation Reasons Chart
# -------------------------
def get_cancel_reasons(request):
    reasons = CancelReason.objects.all()

    data = {r.reason: r.count for r in reasons}

    return JsonResponse(data)


# -------------------------
# 5. Refund Stats
# -------------------------
def get_refund_stats(request):
    refunds = Refund.objects.all()

    data = [
        {"order_id": r.order_id, "status": r.get_status_display()}
        for r in refunds
    ]

    return JsonResponse(data, safe=False)


# -------------------------
# 6. Notifications Saved
# -------------------------
def get_admin_notifications(request):
    from .models import AdminNotification  # if exists

    data = [
        {"title": n.title, "message": n.message}
        for n in AdminNotification.objects.order_by("-created_at")[:20]
    ]

    return JsonResponse(data, safe=False)



from django.http import JsonResponse
from django.utils.timezone import localdate
from .models import Order

# ------------------------------------------
# DAY-WISE ORDER ISSUE STATS
# ------------------------------------------
def get_issue_stats(request):
    today = localdate()

    cancelled = Order.objects.filter(status="Cancelled", created_at__date=today).count()
    returned = Order.objects.filter(status="Returned", created_at__date=today).count()
    replacement = Order.objects.filter(status="Replacement_Requested", created_at__date=today).count()

    return JsonResponse({
        "cancelled": cancelled,
        "returned": returned,
        "replacement": replacement
    })


# views.py
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Count, Sum, Q
from datetime import timedelta, date, datetime
import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment

from .models import Order, Refund  # adjust import path if in different app

# ---------- Helper ----------
def summarize_range(start_date, end_date):
    """
    Return aggregated totals for orders/refunds in the inclusive date range.
    start_date / end_date are date objects (not datetimes)
    """
    # Orders created within date range
    orders_qs = Order.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)

    total_orders = orders_qs.count()
    total_delivered = Order.objects.filter(status="Delivered", delivered_time__date__gte=start_date, delivered_time__date__lte=end_date).count()
    total_cancelled = Order.objects.filter(status="Cancelled", cancelled_time__date__gte=start_date, cancelled_time__date__lte=end_date).count()

    # Refund/Replacement requests created within date range (Refund model stores request_date)
    refunds_qs = Refund.objects.filter(request_date__date__gte=start_date, request_date__date__lte=end_date)
    total_returned = refunds_qs.filter(request_type="Refund").count()
    total_replacement = refunds_qs.filter(request_type="Replacement").count()

    # Earnings = sum of delivered order total_price within period minus refunded amounts (REFUNDED) within period
    delivered_sum = Order.objects.filter(
        status="Delivered",
        delivered_time__date__gte=start_date,
        delivered_time__date__lte=end_date
    ).aggregate(total=Sum("total_price"))["total"] or 0

    refunded_sum = Refund.objects.filter(
        status="REFUNDED",
        request_date__date__gte=start_date,
        request_date__date__lte=end_date
    ).aggregate(total=Sum("refund_amount"))["total"] or 0

    total_earning = delivered_sum - refunded_sum

    return {
        "total_orders": total_orders,
        "total_delivered": total_delivered,
        "total_cancelled": total_cancelled,
        "total_returned": total_returned,
        "total_replacement": total_replacement,
        "delivered_sum": float(delivered_sum),
        "refunded_sum": float(refunded_sum),
        "total_earning": float(total_earning),
    }


# ---------- JSON endpoints ----------
def daily_summary_json(request):
    """Return summary for today (JSON)"""
    today = timezone.localdate()
    summary = summarize_range(today, today)
    summary["date"] = today.isoformat()
    return JsonResponse(summary)


def period_summary_json(request):
    """
    Query params:
      start=YYYY-MM-DD
      end=YYYY-MM-DD
    Returns JSON summary for the inclusive period
    """
    start = request.GET.get("start")
    end = request.GET.get("end")
    try:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()
    except Exception:
        return JsonResponse({"error": "Invalid start/end. Use YYYY-MM-DD"}, status=400)

    summary = summarize_range(start_date, end_date)
    summary["start"] = start_date.isoformat()
    summary["end"] = end_date.isoformat()
    return JsonResponse(summary)


# ---------- Excel export endpoints ----------
def _write_sheet_header(ws, headers):
    bold = Font(bold=True)
    for col, head in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=head)
        cell.font = bold
        cell.alignment = Alignment(horizontal="center")


def export_summary_excel(request):
    """
    Export day-wise rows for a range as an Excel file.
    Query params:
      start=YYYY-MM-DD
      end=YYYY-MM-DD
    The sheet will contain one row per day between start and end (inclusive)
    and also a summary bottom row.
    """
    start = request.GET.get("start")
    end = request.GET.get("end")
    if not start or not end:
        return JsonResponse({"error": "Provide start & end YYYY-MM-DD"}, status=400)

    try:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()
    except Exception:
        return JsonResponse({"error": "Invalid date format"}, status=400)

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    # Build workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Daily Summary"

    headers = [
        "Date",
        "Total Orders",
        "Delivered",
        "Cancelled",
        "Returned (Refund Req)",
        "Replacement Req",
        "Delivered Sum",
        "Refunded Sum",
        "Earning (Delivered - Refunded)"
    ]
    _write_sheet_header(ws, headers)

    # iterate day by day
    row = 2
    cur = start_date
    totals = {
        "total_orders": 0,
        "total_delivered": 0,
        "total_cancelled": 0,
        "total_returned": 0,
        "total_replacement": 0,
        "delivered_sum": 0,
        "refunded_sum": 0,
        "total_earning": 0,
    }
    while cur <= end_date:
        s = summarize_range(cur, cur)
        ws.cell(row=row, column=1, value=cur.isoformat())
        ws.cell(row=row, column=2, value=s["total_orders"])
        ws.cell(row=row, column=3, value=s["total_delivered"])
        ws.cell(row=row, column=4, value=s["total_cancelled"])
        ws.cell(row=row, column=5, value=s["total_returned"])
        ws.cell(row=row, column=6, value=s["total_replacement"])
        ws.cell(row=row, column=7, value=s["delivered_sum"])
        ws.cell(row=row, column=8, value=s["refunded_sum"])
        ws.cell(row=row, column=9, value=s["total_earning"])

        for k in totals:
            totals[k] += s[k]

        row += 1
        cur += timedelta(days=1)

    # totals row
    ws.cell(row=row, column=1, value="TOTAL")
    ws.cell(row=row, column=2, value=totals["total_orders"])
    ws.cell(row=row, column=3, value=totals["total_delivered"])
    ws.cell(row=row, column=4, value=totals["total_cancelled"])
    ws.cell(row=row, column=5, value=totals["total_returned"])
    ws.cell(row=row, column=6, value=totals["total_replacement"])
    ws.cell(row=row, column=7, value=totals["delivered_sum"])
    ws.cell(row=row, column=8, value=totals["refunded_sum"])
    ws.cell(row=row, column=9, value=totals["total_earning"])

    # auto-size columns
    for i, _ in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(i)].width = 18

    # prepare response
    filename = f"order_summary_{start_date.isoformat()}_to_{end_date.isoformat()}.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def export_month_excel(request):
    """
    Export day-wise rows for a full month.
    Query params:
      year=YYYY
      month=MM (1-12)
    """
    year = request.GET.get("year")
    month = request.GET.get("month")
    try:
        y = int(year)
        m = int(month)
        start_date = date(y, m, 1)
        # compute last day of month
        if m == 12:
            end_date = date(y + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(y, m + 1, 1) - timedelta(days=1)
    except Exception:
        return JsonResponse({"error": "Invalid year/month"}, status=400)

    # reuse export_summary_excel logic by delegating
    request.GET = request.GET.copy()
    request.GET["start"] = start_date.isoformat()
    request.GET["end"] = end_date.isoformat()
    return export_summary_excel(request)



@require_POST
@login_required
def remove_from_wishlist(request, pk):
    item = get_object_or_404(Wishlist, id=pk, user=request.user)
    item.delete()
    return JsonResponse({'status': 'success'})
