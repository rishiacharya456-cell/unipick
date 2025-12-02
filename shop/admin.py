from django.contrib import admin
from .models import Product, Category, ProductImage, Review,ProductType,Ingredient,SkinType,HairType

# Inline admin for ProductImage
class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1  # Allows you to add one additional image by default

# Admin view for ProductImage
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'image', 'is_main_image')
    list_filter = ('is_main_image',)  # Filter images by 'is_main_image'
    search_fields = ('product__name',)  # Search images by product name




class ReviewAdmin(admin.ModelAdmin):
    # Columns in list view
    list_display = ('product', 'user', 'rating', 'created_at')

    # Search
    search_fields = ('product__name', 'user__username')

    # Filters
    list_filter = ('rating', 'created_at')

    # Fields made read-only
    readonly_fields = ('user', 'product', 'order_item', 'rating', 'review_text', 'created_at')

    fieldsets = (
        ("User & Product Info", {
            "fields": ("user", "product", "order_item")
        }),
        ("Review Details", {
            "fields": ("rating", "review_text", "created_at")
        }),
    )

from django.contrib import admin
from django.utils import timezone
from django.db.models import Sum, Avg
from datetime import timedelta

from .models import Product, ProductImage, Review, OrderItem


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductAdmin(admin.ModelAdmin):
    change_form_template = "admin/product_change_form.html"

    list_display = (
        'name', 'price', 'old_price', 'category',
        'get_average_rating', 'get_reviews_count',
        'stock', 'delivery_time', 'image'
    )
    search_fields = ('name', 'category__name', 'product_type__name')
    list_filter = ('category', 'product_type', 'ingredients', 'skin_type', 'hair_type')

    filter_horizontal = ('ingredients',)

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'name', 'description', 'price', 'old_price',
                'category', 'image', 'product_type',
                'ingredients', 'skin_type', 'hair_type'
            )
        }),
        ('Specifications', {
            'fields': (
                'brand', 'model_name', 'material', 'color',
                'product_type_name', 'ideal_for', 'plating', 'brand_color'
            )
        }),
        ('Description Details', {
            'fields': ('product_detail', 'about_product')
        }),
        ('Manufacturer Info', {
            'fields': (
                'generic_name', 'country_of_origin',
                'manufacturer_details', 'packer_details'
            )
        }),
        ('Other Details', {
            'fields': (
                'return_policy', 'warranty', 'stock',
                'delivery_time', 'manufacturing_date',
                'expiry_date', 'shipping_cost'
            )
        }),
        ('Trending Settings', {
            'fields': ('is_trending', 'sold_count'),
        }),
    )

    inlines = [ProductImageInline]

    def change_view(self, request, object_id, form_url="", extra_context=None):
        product = Product.objects.filter(pk=object_id).first()
        extra = extra_context or {}

        if product:

            # ✔ Total sales count
            total_sales = OrderItem.objects.filter(product=product).aggregate(
                total=Sum("quantity")
            )["total"] or 0

            # ✔ Product views (if you track)
            total_views = getattr(product, "views", 0)

            # ✔ Average rating
            avg_rating = Review.objects.filter(product=product).aggregate(
                avg=Avg("rating")
            )["avg"] or 0

            # ✔ Sales in last 7 days (IMPORTANT FIX)
            last_week = timezone.now() - timedelta(days=7)
            last_7_days_sales = OrderItem.objects.filter(
                product=product,
                order__created_at__gte=last_week    # ← FIXED HERE
            ).aggregate(total=Sum("quantity"))["total"] or 0

            # ✔ Conversion rate
            conversion_rate = (
                round((total_sales / total_views) * 100, 2)
                if total_views > 0 else 0
            )

            extra.update({
                "total_sales": total_sales,
                "total_views": total_views,
                "avg_rating": round(avg_rating, 1),
                "conversion_rate": conversion_rate,
                "last_7_days_sales": last_7_days_sales,
                "add": False,
            })

        else:
            # Add product page → hide analytics block
            extra["add"] = True

        return super().change_view(request, object_id, form_url, extra)

    # Display helper methods
    def get_average_rating(self, obj):
        return round(obj.get_average_rating(), 1)
    get_average_rating.short_description = 'Avg Rating'

    def get_reviews_count(self, obj):
        return obj.get_reviews_count()
    get_reviews_count.short_description = 'Reviews'


# Register models in admin
admin.site.register(Product, ProductAdmin)
admin.site.register(Category)
admin.site.register(ProductImage, ProductImageAdmin)
admin.site.register(Review, ReviewAdmin)
admin.site.register(ProductType)
admin.site.register(Ingredient)
admin.site.register(SkinType)
admin.site.register(HairType)




from django.contrib import admin
from .models import Rider
   
from django.contrib import admin
from .models import Rider
from django.utils.html import format_html

@admin.register(Rider)
class RiderAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "citizen_number", "vehicle_number", "approved", "created_at")
    list_filter = ("approved", "created_at", "vehicle_type")
    search_fields = ("first_name", "last_name", "citizen_number", "vehicle_number")
    # Show all image previews in detail page
    readonly_fields = (
        "citizen_front_preview", "citizen_back_preview",
        "license_front_preview", "license_back_preview",
        "vehicle_preview", "insurance_preview", 
        "bluebook_front_preview", "bluebook_back_preview", "tax_clearance_preview",
        "face_preview", "thumb_r_preview", "thumb_l_preview"
    )

    fieldsets = (
        ("Personal Information", {
            "fields": ("first_name", "middle_name", "last_name", "father_name", "personal_email", "personal_phone",
                       "province", "district", "municipality", "ward_no", "tole_street")
        }),
        ("Citizenship", {
            "fields": ("citizen_name", "citizen_number", "dob_bs", "dob_ad", "issue_date", "issue_place",
                       "citizen_front", "citizen_front_preview", "citizen_back", "citizen_back_preview")
        }),
        ("License", {
            "fields": ("license_name", "license_number", "license_dob_bs", "license_dob_ad",
                       "license_issue_date", "license_expiry_date",
                       "license_front", "license_front_preview", "license_back", "license_back_preview")
        }),
        ("Vehicle", {
            "fields": ("vehicle_number", "vehicle_type", "manufacturer_year", "manufacturer_company", "vehicle_color", "vehicle_owner",
                       "vehicle_picture", "vehicle_preview",
                       "insurance", "insurance_preview",
                       "bluebook_front_owner", "bluebook_front_preview", 
                       "bluebook_back_owner", "bluebook_back_preview",
                       "tax_clearance", "tax_clearance_preview")
        }),
        ("Biometrics", {
            "fields": ("face_image", "face_preview", "thumb_r", "thumb_r_preview", "thumb_l", "thumb_l_preview")
        }),
        ("Approval", {
            "fields": ("approved", "created_at")
        }),
    )

    # --- Preview Methods ---
    def citizen_front_preview(self, obj):
        if obj.citizen_front:
            return format_html('<img src="{}" width="150"/>', obj.citizen_front.url)
        return "No Image"
    citizen_front_preview.short_description = "Citizenship Front"

    def citizen_back_preview(self, obj):
        if obj.citizen_back:
            return format_html('<img src="{}" width="150"/>', obj.citizen_back.url)
        return "No Image"
    citizen_back_preview.short_description = "Citizenship Back"

    def license_front_preview(self, obj):
        if obj.license_front:
            return format_html('<img src="{}" width="150"/>', obj.license_front.url)
        return "No License Front"
    license_front_preview.short_description = "License Front"

    def license_back_preview(self, obj):
        if obj.license_back:
            return format_html('<img src="{}" width="150"/>', obj.license_back.url)
        return "No License Back"
    license_back_preview.short_description = "License Back"

    def vehicle_preview(self, obj):
        if obj.vehicle_picture:
            return format_html('<img src="{}" width="180"/>', obj.vehicle_picture.url)
        return "No Vehicle Image"
    vehicle_preview.short_description = "Vehicle Picture"

    def insurance_preview(self, obj):
        if obj.insurance:
            return format_html('<img src="{}" width="180"/>', obj.insurance.url)
        return "No Insurance Paper"
    insurance_preview.short_description = "Insurance"

    def bluebook_front_preview(self, obj):
        if obj.bluebook_front_owner:
            return format_html('<img src="{}" width="150"/>', obj.bluebook_front_owner.url)
        return "No Bluebook Front"
    bluebook_front_preview.short_description = "Bluebook Front"

    def bluebook_back_preview(self, obj):
        if hasattr(obj, "bluebook_back_owner") and obj.bluebook_back_owner:
            return format_html('<img src="{}" width="150"/>', obj.bluebook_back_owner.url)
        return "No Bluebook Back"
    bluebook_back_preview.short_description = "Bluebook Back"

    def tax_clearance_preview(self, obj):
        if obj.tax_clearance:
            return format_html('<img src="{}" width="150"/>', obj.tax_clearance.url)
        return "No Tax Clearance"
    tax_clearance_preview.short_description = "Tax Clearance"

    def face_preview(self, obj):
        if obj.face_image:
            return format_html('<img src="{}" width="120"/>', obj.face_image.url)
        return "No Face Image"
    face_preview.short_description = "Face Image"

    def thumb_r_preview(self, obj):
        if obj.thumb_r:
            return format_html('<img src="{}" width="80"/>', obj.thumb_r.url)
        return "No Right Thumb"
    thumb_r_preview.short_description = "Right Thumb"

    def thumb_l_preview(self, obj):
        if obj.thumb_l:
            return format_html('<img src="{}" width="80"/>', obj.thumb_l.url)
        return "No Left Thumb"
    thumb_l_preview.short_description = "Left Thumb"
    
    
from .models import GiftCard
@admin.register(GiftCard)
class GiftCardAdmin(admin.ModelAdmin):
    list_display = ('code', 'user', 'type', 'amount', 'expiry_date', 'is_used')
    list_filter = ('type', 'is_used')
    search_fields = ('code', 'user__username')
    

from django.contrib import admin, messages
from django.conf import settings
from django.core.mail import send_mail
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from decimal import Decimal

from .models import Refund, Wallet, RiderNotification, CustomerNotification, Order
from .utils import notify_rider, notify_customer

# shop/admin.py
from django.contrib import admin, messages
from django import forms
from django.urls import path
from django.http import JsonResponse
from django.conf import settings
from decimal import Decimal
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.core.mail import send_mail
from .models import Refund, Rider, Wallet, RiderNotification, CustomerNotification

# ------------------------------
# Custom Form
# ------------------------------
class RefundAdminForm(forms.ModelForm):
    class Meta:
        model = Refund
        fields = "__all__"

    class Media:
        js = ("admin/js/refund_autofill.js",)


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    form = RefundAdminForm

    list_display = (
        "id", "user", "order", "refund_amount",
        "status", "get_assigned_rider", "request_type", "request_date"
    )

    list_filter = ("status", "request_type", "request_date")
    search_fields = ("user__username", "order__id")

    readonly_fields = ("request_date",)

    fieldsets = (
        ("Refund Information", {
            "fields": (
                "user", "order",
                "refund_amount", "reason",
                "request_type", "return_method",
            ),
        }),

        ("Customer Details", {
            "fields": (
                "phone_number",
                "pickup_address",
            ),
            "description": "Customer contact & pickup information.",
        }),

        ("Refund Destination (Auto-shown by method)", {
            "fields": (
                "bank_name",
                "account_number",
                "account_holder",
                "qr_image",
            ),
            "description": "<b>Bank / QR fields will auto-show based on return method.</b>",
        }),

        ("Rider & Status", {
            "fields": ("status", "assigned_rider"),
        }),

        ("Rider Details (Auto-filled)", {
            "fields": ("rider_name", "rider_phone", "vehicle_number", "vehicle_color"),
        }),

        ("Admin Notes", {"fields": ("admin_note",)}),
    )

    class Media:
        js = ("admin/js/refund_dynamic_fields.js",)

    # ----------------------------
    # Assigned Rider Display
    # ----------------------------
    def get_assigned_rider(self, obj):
        rider = obj.assigned_rider or getattr(obj.order, "assigned_rider", None)
        if rider:
            name = f"{rider.first_name} {rider.last_name}".strip()
            return name if name else "Rider"
        return "—"
    get_assigned_rider.short_description = "Assigned Rider"

    # ----------------------------
    # Dynamic Status Options
    # ----------------------------
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        if not obj:
            return form

        # Refund flow
        if obj.request_type == "Refund":
            form.base_fields["status"].choices = [
                ('REFUND_REQUESTED', 'Refund Requested'),
                ('RETURN_PROCESSING', 'Return Processing'),
                ('RETURN_APPROVED', 'Return Approved'),
                ('PICKING_RIDER_ASSIGNED', 'Picking Rider Assigned'),
                ('PICKED', 'Picked'),
                ('On the Way to Warehouse', 'On the Way to Warehouse'),
                ('RETURN_PRODUCT_VERIFIED', 'Return Product Verified'),
                ('DROP_TO_WAREHOUSE', 'Drop to Warehouse'),
                ('REFUND_PROCESSING', 'Refund Processing'),
                ('REFUND_APPROVED', 'Refund Approved'),
                ('REFUNDED', 'Refunded'),
            ]

        # Replacement flow
        else:
            form.base_fields["status"].choices = [
                ('REPLACEMENT_REQUESTED', 'Replacement Requested'),
                ('REPLACEMENT_PROCESSING', 'Replacement Processing'),
                ('REPLACEMENT_APPROVED', 'Replacement Approved'),
                ('REPLACED_PRODUCT_COLLECTED', 'Replaced Product Collected'),
                ('REPLACED_ON_THE_WAY', 'Replaced — On The Way'),
                ('REPLACED_PRODUCT_VERIFIED', 'Replaced Product Verified'),
                ('PRODUCT_REPLACED', 'Product Replaced'),
                ('REPLACED_ON_THE_WAY_WAREHOUSE', 'On The Way to Warehouse'),
                ('REPLACED_DROP_TO_WAREHOUSE', 'Replaced Product Drop to Warehouse'),
                ('REPLACED', 'Replaced (final)'),
            ]

        return form

    # ----------------------------
    # Save Logic
    # ----------------------------
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        order = obj.order
        customer = obj.user
        rider = obj.assigned_rider or getattr(order, "assigned_rider", None)

        # Auto-fill rider details
        if rider:
            obj.rider_name = f"{rider.first_name} {rider.last_name}".strip()
            obj.rider_phone = rider.personal_phone
            obj.vehicle_number = rider.vehicle_number
            obj.vehicle_color = rider.vehicle_color
            obj.save()

        # Auto-credit wallet if refunded
        if change and obj.status == "REFUNDED" and obj.return_method == "UniPick Cash":
            from decimal import Decimal
            from .models import Wallet, CustomerNotification

            wallet, _ = Wallet.objects.get_or_create(user=customer)
            wallet.balance += Decimal(obj.refund_amount or 0)
            wallet.save(update_fields=["balance"])

            CustomerNotification.objects.create(
                user=customer,
                message=f"₹{obj.refund_amount} refund completed successfully."
            )

    
    
    # shop/admin.py
from django.contrib import admin
from .models import Signup

@admin.register(Signup)
class SignupAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'created_at')
    
    
from django.contrib import admin
from django.core.mail import send_mail
from .models import Order, OrderItem, Rider, Delivery, Refund, GiftCard, Address, Customer, Notification
from .utils import notify_rider  # ✅ Make sure this is imported
from django.conf import settings

from django.contrib import admin
from django.core.mail import send_mail
from django.conf import settings
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Order, RiderNotification, CustomerNotification
from .utils import notify_rider, notify_customer  # You’ll add notify_customer next

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'status', 'assigned_rider',
        'total_price', 'created_at', 'delivery_date', 'delivered_time'
    )

    list_filter = (
        'status', 'payment_method', 'created_at', 'delivery_date'
    )

    search_fields = (
        'user__username',
        'assigned_rider__first_name',
        'assigned_rider__last_name',
        'status'
    )

    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Order Information', {
            'fields': (
                'user', 'total_price', 'shipping_address',
                'shipping_cost', 'tax', 'payment_method'
            )
        }),

        ('Rider & Status', {
            'fields': ('assigned_rider', 'status'),
            'description': (
                "<b>🟩 Note:</b> When you assign a rider or change the status to "
                "<b>Picked</b>, real-time notifications will be sent to both "
                "the rider and the customer."
            )
        }),

        ('Delivery Details', {
            'fields': (
                'delivery_date', 'expected_delivery',
                'delivered_time', 'delivery_photo'
            )
        }),

        ('Cancellation Info', {
            'fields': (
                'cancelled_reason', 'cancelled_by_rider', 'cancelled_time'
            )
        }),

        ('Verification', {
            'fields': ('otp_code', 'otp_verified')
        }),
    )

    # ---------------------------------------------------------------
    # OVERRIDE SAVE MODEL
    # ---------------------------------------------------------------
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        channel_layer = get_channel_layer()
        rider = getattr(obj, 'assigned_rider', None)
        customer = obj.user

        # -----------------------------------------------------------
        # 1. Rider newly assigned
        # -----------------------------------------------------------
        if change and 'assigned_rider' in form.changed_data and rider:
            message = (
                f"🆕 Order #{obj.id} has been assigned to you. "
                "Please collect it from the store."
            )

            RiderNotification.objects.create(
                rider=rider, message=message
            )

            try:
                notify_rider(rider.id, message)
                print(f"✅ Rider {rider.id} assigned notification sent for Order #{obj.id}")
            except Exception as e:
                print(f"❌ Rider WebSocket error: {e}")

        # -----------------------------------------------------------
        # 2. Status Change Handling
        # -----------------------------------------------------------
        if change and 'status' in form.changed_data:

            rider_msg = None
            customer_msg = None

            # ----------------------
            # Assigned to rider
            # ----------------------
            if obj.status == 'Assigned_to_Rider':
                rider_msg = f"🆕 Order #{obj.id} assigned to you."
                customer_msg = f"🚴 Your order #{obj.id} has been assigned to a rider."

            # ----------------------
            # Picked
            # ----------------------
            elif obj.status == 'Picked':
                if rider:
                    rider_msg = "✅ You have picked the order. Please deliver on time."
                    customer_msg = (
                        f"📦 Your order #{obj.id} has been picked by "
                        f"{rider.first_name} {rider.last_name}.\n"
                        f"📞 Contact: {rider.personal_phone}\n"
                        f"🚘 Vehicle: {rider.vehicle_number} ({rider.vehicle_color})"
                    )
                else:
                    customer_msg = (
                        f"📦 Your order #{obj.id} has been picked by our rider."
                    )

            # ----------------------
            # Delivered
            # ----------------------
            elif obj.status == 'Delivered':
                rider_msg = "🎉 Order delivered successfully!"
                customer_msg = (
                    f"🎉 Congratulations! Your order #{obj.id} "
                    "has been delivered successfully."
                )

            # ----------------------
            # Cancelled
            # ----------------------
            elif obj.status == 'Cancelled':
                rider_msg = "❌ Order cancelled."
                customer_msg = (
                    f"❌ Your order #{obj.id} has been cancelled.\n"
                    f"Reason: {obj.cancelled_reason or 'Not specified.'}"
                )

            # -------------------------------------------------------
            # SEND NOTIFICATIONS (RIDER)
            # -------------------------------------------------------
            if rider and rider_msg:
                RiderNotification.objects.create(
                    rider=rider, message=rider_msg
                )
                try:
                    notify_rider(rider.id, rider_msg)
                    print(f"📨 Rider notified for order {obj.id}: {rider_msg}")
                except Exception as e:
                    print(f"❌ Rider WebSocket error: {e}")

            # -------------------------------------------------------
            # SEND NOTIFICATIONS (CUSTOMER)
            # -------------------------------------------------------
            if customer_msg:
                CustomerNotification.objects.create(
                    user=customer, message=customer_msg
                )
                try:
                    notify_customer(obj.id, customer_msg)
                    print(f"📨 Customer notified for order {obj.id}: {customer_msg}")
                except Exception as e:
                    print(f"❌ Customer WebSocket error: {e}")

            # -------------------------------------------------------
            # SEND EMAIL (When Picked)
            # -------------------------------------------------------
            if obj.status == 'Picked' and rider:
                email_message = (
                    f"Hello {customer.username},\n\n"
                    f"Your order #{obj.id} has been picked!\n"
                    f"Rider: {rider.first_name} {rider.last_name}\n"
                    f"Phone: {rider.personal_phone}\n"
                    f"Vehicle: {rider.vehicle_number} ({rider.vehicle_color})\n"
                    f"Expected Delivery: {obj.delivery_date or 'Not specified'}\n\n"
                    "Thank you for shopping with UniPick!"
                )
                try:
                    send_mail(
                        subject=f"Your Order #{obj.id} has been picked!",
                        message=email_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[customer.email],
                        fail_silently=True,
                    )
                    print(f"📩 Email sent to {customer.username}")
                except Exception as e:
                    print(f"❌ Email sending failed: {e}")

     
from .models import RiderNotification

@admin.register(RiderNotification)
class RiderNotificationAdmin(admin.ModelAdmin):
    list_display = ('rider', 'message', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    
    
from django.contrib import admin
from .models import  RiderReview




@admin.register(RiderReview)
class RiderReviewAdmin(admin.ModelAdmin):
    list_display = ("user", "order", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("user__username", "order__id")
    readonly_fields = ("user", "order", "rating", "review", "created_at")

    fieldsets = (
        ("User & Order Info", {
            "fields": ("user", "order")
        }),
        ("Rider Feedback", {
            "fields": ("rating", "review", "created_at")
        }),
    )

from django.contrib import admin
from .models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'reward_points',
        'membership_tier',
        'membership_valid_until',
        'balance',
        'totp_enabled',
    )

    search_fields = ('user__username',)

    readonly_fields = ('totp_secret',)
    
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.admin.sites import NotRegistered

from .models import AdminNotification, AdminRole, AdminAccount

User = get_user_model()


# --------------------------------
# ADMIN NOTIFICATION
# --------------------------------
@admin.register(AdminNotification)
class AdminNotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "message", "created_at", "seen")
    list_filter = ("seen", "created_at")
    search_fields = ("title", "message")

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.admin.sites import NotRegistered

# -------------------------------
# INLINE FOR ADMIN ACCOUNT
# -------------------------------
class AdminAccountInline(admin.StackedInline):
    model = AdminAccount
    can_delete = False
    fk_name = "user"
    extra = 0
    fields = ("role", "phone")  # NEW FIELD ADDED HERE


# -------------------------------
# EXTEND USER ADMIN
# -------------------------------

class UserAdmin(BaseUserAdmin):
    inlines = [AdminAccountInline]
    list_display = ("username", "email", "is_staff", "is_active", "is_superuser")
    list_filter = ("is_staff", "is_superuser", "is_active")


# -------------------------------
# UNREGISTER SAFE
# -------------------------------
try:
    admin.site.unregister(User)
except NotRegistered:
    pass

admin.site.register(User, UserAdmin)


# --------------------------------
# ADMIN ROLE
# --------------------------------
@admin.register(AdminRole)
class AdminRoleAdmin(admin.ModelAdmin):
    list_display = ("name",)

from django.contrib import admin
from django.conf import settings
from .models import SubAdmin, AdminRole

# --------------------------
# REGISTER SUB ADMIN
# --------------------------
@admin.register(SubAdmin)
class SubAdminAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "role")
    search_fields = ("user__username", "phone")
    list_filter = ("role",)

