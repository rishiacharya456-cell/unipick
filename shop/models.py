from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from datetime import date



# Custom User Model
class User(AbstractUser):
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)  # Optional phone field

    def __str__(self):
        return self.username


class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class ProductType(models.Model):
      name = models.CharField(max_length=255)
category = models.ForeignKey(Category, on_delete=models.CASCADE, default=1)  # Assuming you want to default to Category with ID 1

def __str__(self):
        return self.name
    
class Ingredient(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='ingredients_list')
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name

# SkinType model
class SkinType(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name
class HairType(models.Model):
    name = models.CharField(max_length=255)
    category = models.ForeignKey(Category, related_name='hair_types', on_delete=models.CASCADE, default=1)  # Use a default category ID

    def __str__(self):
        return self.name
    def __str__(self):
        return self.name
    
    
from django.db import models

class Ingredient(models.Model):
    name = models.CharField(max_length=255)
    category = models.ForeignKey('Category', on_delete=models.CASCADE, default=1)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=255)
    ingredients = models.ManyToManyField(Ingredient, blank=True)  # FIXED & CLEAN

    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    old_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    category = models.ForeignKey('Category', on_delete=models.CASCADE, related_name="products")
    image = models.ImageField(upload_to='product_images/', blank=True, null=True)

    product_type = models.ForeignKey('ProductType', on_delete=models.SET_NULL, null=True, blank=True)
    skin_type = models.ForeignKey('SkinType', on_delete=models.SET_NULL, null=True, blank=True)
    hair_type = models.ForeignKey('HairType', on_delete=models.SET_NULL, null=True, blank=True)

    # Specifications
    brand = models.CharField(max_length=255, blank=True, null=True)
    model_name = models.CharField(max_length=255, blank=True, null=True)
    material = models.CharField(max_length=255, blank=True, null=True)
    color = models.CharField(max_length=100, blank=True, null=True)
    product_type_name = models.CharField(max_length=255, blank=True, null=True)
    ideal_for = models.CharField(max_length=255, blank=True, null=True)
    plating = models.CharField(max_length=255, blank=True, null=True)
    brand_color = models.CharField(max_length=100, blank=True, null=True)

    # Description
    product_detail = models.TextField(blank=True, null=True)
    about_product = models.TextField(blank=True, null=True)

    # Manufacturer Info
    generic_name = models.CharField(max_length=255, blank=True, null=True)
    country_of_origin = models.CharField(max_length=255, blank=True, null=True)
    manufacturer_details = models.TextField(blank=True, null=True)
    packer_details = models.TextField(blank=True, null=True)

    # Other Details
    return_policy = models.TextField(blank=True, null=True)
    warranty = models.TextField(blank=True, null=True)
    stock = models.IntegerField(default=10)
    delivery_time = models.CharField(max_length=50, default='1 - 3 days')
    manufacturing_date = models.DateField(blank=True, null=True)
    expiry_date = models.DateField(blank=True, null=True)
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)

    is_trending = models.BooleanField(default=False)
    sold_count = models.PositiveIntegerField(default=0)

    views = models.PositiveIntegerField(default=0)
    purchases = models.PositiveIntegerField(default=0)

    def get_average_rating(self):
        reviews = self.reviews.all()
        if reviews.exists():
            return sum([review.rating for review in reviews]) / reviews.count()
        return 0

    def get_reviews_count(self):
        return self.reviews.count()

    def __str__(self):
        return self.name

    
class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="additional_images")
    image = models.ImageField(upload_to='product_images/')
    alt_text = models.CharField(max_length=255, blank=True, null=True)  # Optional alt_text field
    is_main_image = models.BooleanField(default=False)  # Add this field to mark the main image


def __str__(self):
        return f"Image for {self.product.name}"


class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)


    def __str__(self):
        return f"Cart of {self.user.username}"
    
class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    
      
     
    @property
    def total_price(self):
        return self.product.price * self.quantity


    def __str__(self):
        return f"{self.product.name} in {self.cart.user.username}'s cart"
    
    
    

from decimal import Decimal
from django.conf import settings
from django.db import models
from decimal import Decimal

class Order(models.Model):
    PAYMENT_CHOICES = [
        ('esewa', 'eSewa'),
        ('khalti', 'Khalti by IME'),
        ('fonepay', 'Fonepay'),
        ('credit_card', 'Credit Card'),
        ('debit_card', 'Debit Card'),
        ('cod', 'Cash on Delivery'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Assigned', 'Assigned to Rider'),
        ('Picked', 'Picked'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_address = models.TextField(null=True, blank=True)
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2)
    tax = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='cod')
    assigned_rider = models.ForeignKey(
        'Rider', on_delete=models.SET_NULL, null=True, blank=True, related_name='orders'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    delivery_date = models.DateField(null=True, blank=True)
    expected_delivery = models.DateTimeField(null=True, blank=True)
    delivery_photo = models.ImageField(upload_to='deliveries/', null=True, blank=True)
    otp_code = models.CharField(max_length=6, null=True, blank=True)
    otp_verified = models.BooleanField(default=False)

    cancelled_reason = models.TextField(null=True, blank=True)
    cancelled_by_rider = models.BooleanField(default=False)
    cancelled_time = models.DateTimeField(null=True, blank=True)
    delivered_time = models.DateTimeField(null=True, blank=True)

    # Flags
    is_cancel_requested = models.BooleanField(default=False)
    is_return_requested = models.BooleanField(default=False)
    is_reviewed = models.BooleanField(default=False)

    # Deductions
    redeemed_points = models.PositiveIntegerField(default=0)
    redeemed_value = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    wallet_used_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    giftcard_used_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def calculate_redeemed_value(self):
        """Calculate ₹ value based on membership tier."""
        membership = getattr(self.user.userprofile, 'membership', 'basic')  # fallback
        points = Decimal(self.redeemed_points)

        conversion_rates = {
            'basic': Decimal('50'),
            'bronze': Decimal('40'),
            'silver': Decimal('30'),
            'gold': Decimal('20'),
            'platinum': Decimal('10'),
        }

        divisor = conversion_rates.get(membership.lower(), Decimal('50'))
        return points / divisor  # ₹ value

    def save(self, *args, **kwargs):
        # Auto-calculate redeemed value whenever points are set
        if self.redeemed_points > 0:
            self.redeemed_value = self.calculate_redeemed_value()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order {self.id} - {self.user.username}"

    
class OrderItem(models.Model):
    order = models.ForeignKey("Order", on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("Product", on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)

    def get_total(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.product.name} (x{self.quantity})"

    @property
    def product_name(self):
        return self.product.name

    @property
    def product_image(self):
        """Return image URL or fallback image"""
        if self.product.image:
            return self.product.image.url
        return "/static/images/default-product.png"

    @property
    def product_delivery_time(self):
        """Return the product delivery time info"""
        return self.product.delivery_time if self.product.delivery_time else "Delivery time not available"

class Rider(models.Model):
    # Basic Info
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=20, null=True, blank=True, unique=True)
    email = models.EmailField(blank=True, null=True)
    language = models.CharField(max_length=10, default="en")

    # Citizenship
    citizen_name = models.CharField(max_length=100, null=True, blank=True)
    citizen_number = models.CharField(max_length=50, null=True, blank=True)
    citizen_front = models.ImageField(upload_to="citizenship/", null=True, blank=True)
    citizen_back = models.ImageField(upload_to="citizenship/", null=True, blank=True)

    # License
    license_front = models.ImageField(upload_to="license/", null=True, blank=True)
    license_back = models.ImageField(upload_to="license/", null=True, blank=True)

    # Vehicle
    vehicle_number = models.CharField(max_length=50, null=True, blank=True)
    vehicle_type = models.CharField(max_length=50, null=True, blank=True)
    bluebook_front = models.ImageField(upload_to="bluebook/", null=True, blank=True)
    bluebook_back = models.ImageField(upload_to="bluebook/", null=True, blank=True)
    insurance = models.ImageField(upload_to="insurance/", null=True, blank=True)
    vehicle_photo = models.ImageField(upload_to="vehicle/", null=True, blank=True)
    middle_name = models.CharField(max_length=100, blank=True, null=True)
    father_name = models.CharField(max_length=100, blank=True, null=True)
    dob_ad = models.DateField(blank=True, null=True)
    dob_bs = models.CharField(max_length=20, blank=True, null=True)
    province = models.CharField(max_length=50, blank=True, null=True)
    district = models.CharField(max_length=50, blank=True, null=True)
    municipality = models.CharField(max_length=100, blank=True, null=True)
    ward_no = models.CharField(max_length=10, blank=True, null=True)
    tole_street = models.CharField(max_length=100, blank=True, null=True)
    license_number = models.CharField(max_length=50, blank=True, null=True)
    license_name = models.CharField(max_length=100, blank=True, null=True)
    license_issue_date = models.DateField(blank=True, null=True)
    license_expiry_date = models.DateField(blank=True, null=True)
    vehicle_color = models.CharField(max_length=50, blank=True, null=True)
    vehicle_owner = models.CharField(max_length=100, blank=True, null=True)
    manufacturer_year = models.CharField(max_length=10, blank=True, null=True)
    manufacturer_company = models.CharField(max_length=100, blank=True, null=True)
    bluebook_front_owner = models.ImageField(upload_to="bluebook/", null=True, blank=True)
    bluebook_back_owner = models.ImageField(upload_to="bluebook/", null=True, blank=True)
    tax_clearance = models.ImageField(upload_to="tax_clearance/", null=True, blank=True)
    vehicle_picture = models.ImageField(upload_to="vehicle/", null=True, blank=True)
    personal_email = models.EmailField(blank=True, null=True)
    personal_phone = models.CharField(max_length=20, blank=True, null=True)

# Citizenship Issue Place & Date
    issue_place = models.CharField(max_length=100, blank=True, null=True)
    issue_date = models.DateField(blank=True, null=True)

# License Details
    license_dob_bs = models.CharField(max_length=20, blank=True, null=True)   # DOB in BS
    license_dob_ad = models.DateField(blank=True, null=True)         
    phone = models.CharField(max_length=15, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    face_image = models.ImageField(upload_to="biometric/face/", null=True, blank=True)
    thumb_r = models.ImageField(upload_to="biometric/thumbs/", null=True, blank=True)
    thumb_l = models.ImageField(upload_to="biometric/thumbs/", null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    current_lat = models.FloatField(null=True, blank=True)
    current_lng = models.FloatField(null=True, blank=True)
    # DOB in AD

    password = models.CharField(max_length=255, blank=True, null=True)


    # Biometrics
    face_image = models.ImageField(upload_to="biometric/face/", null=True, blank=True)
    thumb_r = models.ImageField(upload_to="biometric/thumbs/", null=True, blank=True)
    thumb_l = models.ImageField(upload_to="biometric/thumbs/", null=True, blank=True)

    # Approval
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    
    def save(self, *args, **kwargs):
        # Hash password only if it’s new or not hashed
        if self.password and not self.password.startswith('pbkdf2_'):
            self.password = make_password(self.password)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name or ''} {self.last_name or ''} ({self.phone})"
    

class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # explicit app label to avoid resolution issues
    order_item = models.ForeignKey('shop.OrderItem', on_delete=models.CASCADE, null=True, blank=True)

    rating = models.DecimalField(max_digits=2, decimal_places=1, default=5)  # e.g. 4.5
    review_text = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review by {self.user.username} on {self.product.name}"



 
    
class Customer(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.name


class Delivery(models.Model):
    STATUS_CHOICES = [
        ("Assigned", "Assigned"),
        ("Picked", "Picked Up"),
        ("Delivered", "Delivered"),
    ]
    rider = models.ForeignKey(Rider, on_delete=models.CASCADE, related_name="deliveries")
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    order_id = models.CharField(max_length=30)
    address = models.TextField()
    lat = models.FloatField()
    lng = models.FloatField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Assigned")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    date = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.order_id} - {self.status}"


class Notification(models.Model):
    user = models.ForeignKey(Rider, on_delete=models.CASCADE)
    message = models.TextField()
    date = models.DateTimeField(default=timezone.now)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - {self.message[:30]}"
    
    
class GiftCard(models.Model):
    CARD_TYPES = [
        ('CASH', 'Cash Voucher'),
        ('FREEDEL', 'Free Delivery'),
        ('OFFER', 'Festival / Special Offer'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    code = models.CharField(max_length=20, unique=True)
    type = models.CharField(max_length=10, choices=CARD_TYPES, default='CASH')
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    description = models.CharField(max_length=255, blank=True)
    expiry_date = models.DateField()
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_type_display()} - {self.code}"

    def is_valid(self):
        return not self.is_used and timezone.now().date() <= self.expiry_date
  
  
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from decimal import Decimal
 # adjust import path
from .models import Order    # adjust import path



class Refund(models.Model):
    # 🧾 Status Choices
    STATUS_CHOICES = [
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

        # Replacement flow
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

        # other
        ('REJECTED', 'Rejected'),
    ]

    RETURN_METHOD_CHOICES = [
        ('UniPick Cash', 'UniPick Cash'),
        ('Wallet', 'Wallet'),
        ('Bank Transfer', 'Bank Transfer'),
        ('QR', 'QR'),
        ('Replacement', 'Replacement'),
    ]

    REQUEST_TYPE_CHOICES = [
        ('Refund', 'Refund'),
        ('Replacement', 'Replacement'),
    ]

    # 🧍 Core Fields
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    order = models.ForeignKey('shop.Order', on_delete=models.CASCADE)
    reason = models.TextField()
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2)
    request_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='REFUND_REQUESTED')
    admin_note = models.TextField(blank=True, null=True)
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPE_CHOICES, default='Refund')
    return_method = models.CharField(max_length=30, choices=RETURN_METHOD_CHOICES, default='UniPick Cash')

    otp_code = models.CharField(max_length=6, blank=True, null=True)
    otp_sent_time = models.DateTimeField(blank=True, null=True)
    otp_verified_time = models.DateTimeField(blank=True, null=True)

    # 🔹 Refund destination details
    bank_name = models.CharField(max_length=100, null=True, blank=True)
    account_number = models.CharField(max_length=100, null=True, blank=True)
    account_holder = models.CharField(max_length=100, null=True, blank=True)

    # 📱 User's Phone (for refund communication)
    phone_number = models.CharField(max_length=20, null=True, blank=True)

    # 🏠 NEW — Pickup Address
    pickup_address = models.TextField(null=True, blank=True)

    # 📱 QR Refund
    qr_image = models.ImageField(upload_to="refund_qr/", blank=True, null=True)

    # ⭐ Saved Method (Optional)
    saved_method_name = models.CharField(max_length=255, blank=True, null=True)
    saved_method_number = models.CharField(max_length=50, blank=True, null=True)

    # 🚴 Rider info
    assigned_rider = models.ForeignKey(
        'shop.Rider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='refunds_assigned',
    )
    rider_name = models.CharField(max_length=100, blank=True, null=True)
    rider_phone = models.CharField(max_length=20, blank=True, null=True)
    vehicle_number = models.CharField(max_length=20, blank=True, null=True)
    vehicle_color = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"Refund {self.id} - Order {self.order.id} ({self.status})"

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        old_status = None

        if not is_new and self.pk:
            old_status = Refund.objects.filter(pk=self.pk).values_list("status", flat=True).first()

        # Auto set rider assigned status
        if (
            self.assigned_rider and
            self.status in ['REFUND_REQUESTED', 'RETURN_APPROVED', 'RETURN_PROCESSING']
        ):
            self.status = 'PICKING_RIDER_ASSIGNED'

        super().save(*args, **kwargs)

        # 💸 Auto-credit wallet when refunded via UniPick Cash
        if (
            self.return_method == "UniPick Cash"
            and self.status == "REFUNDED"
            and old_status != "REFUNDED"
        ):
            from .models import Wallet
            with transaction.atomic():
                wallet, _ = Wallet.objects.get_or_create(user=self.user)
                wallet.balance += Decimal(self.refund_amount)
                wallet.save(update_fields=["balance"])



class Address(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=50, default="Home")  # e.g. "Home", "Office"
    address_line = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=10, blank=True, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.label} - {self.address_line[:30]}"

from django.db import models
from django.conf import settings
from datetime import timedelta
from django.utils import timezone

from django.db import models
from django.conf import settings

class UserProfile(models.Model):
    # 🔑 LINKED USER ACCOUNT
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # 📱 USER DETAILS
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    selected_avatar = models.URLField(blank=True, null=True)

    # 🥇 MEMBERSHIP / REWARDS
    reward_points = models.PositiveIntegerField(default=0)
    membership_tier = models.CharField(max_length=50, default="EverPick Basic")
    membership_valid_until = models.DateField(blank=True, null=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    # 🔐 2FA / GOOGLE AUTHENTICATOR
    totp_secret = models.CharField(max_length=32, blank=True, null=True)
    totp_enabled = models.BooleanField(default=False)

    # ==========================
    #      🔧 HELPER METHODS
    # ==========================

    def get_conversion_rate(self):
        """Returns points → ₹ conversion rate."""
        tier = self.membership_tier.lower()
        if "platinum" in tier:
            return 20  # 20 points = ₹1
        elif "gold" in tier:
            return 30
        elif "silver" in tier:
            return 40
        elif "everpick basic" in tier or "bronze" in tier:
            return 50
        return 50  # default fallback

    def get_point_value_in_cash(self):
        """Return rupee equivalent of reward points."""
        rate = self.get_conversion_rate()
        if rate == 0:
            return 0
        return round(self.reward_points / rate, 2)

    def __str__(self):
        return f"{self.user.username} profile"


    # 🧩 Redeem logic
    def redeem_points(self, points_to_redeem):
        """
        Converts points into rupees based on tier and adds it to user's balance.
        """
        if self.reward_points < points_to_redeem:
            return 0  # Not enough points

        rate = self.get_conversion_rate()
        value_in_rs = round(points_to_redeem / rate, 2)
        self.reward_points -= points_to_redeem
        self.balance += value_in_rs
        self.update_membership_tier()
        self.save()

        print(f"💸 {self.user.username} redeemed {points_to_redeem} pts = ₹{value_in_rs}")
        return value_in_rs

    def update_membership_tier(self):
        """Update membership tier based on total reward points"""
        points = self.reward_points

        if points >= 10000:
            self.membership_tier = "Platinum"
        elif points >= 5000:
            self.membership_tier = "Gold"
        elif points >= 1000:
            self.membership_tier = "Silver"
        else:
            self.membership_tier = "EverPick Basic"

        today = timezone.now().date()
        if not self.membership_valid_until or self.membership_valid_until < today:
            self.membership_valid_until = today + timedelta(days=365)

        self.save()

    def add_reward_points(self, amount_spent):
        earned_points = int(amount_spent * 1)
        self.reward_points += earned_points
        self.update_membership_tier()
        self.save()

    def __str__(self):
        return f"{self.user.username} - {self.membership_tier}"



from django.conf import settings
from django.db import models
from django.conf import settings
from django.db import models

class Signup(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, unique=True)
    email = models.EmailField(unique=True)
    address = models.CharField(max_length=255, blank=True)
    selected_avatar = models.URLField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name

class UserInformation(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=20)
    address = models.TextField()

    # 💎 New fields for reward system
    points = models.IntegerField(default=0)
    membership = models.CharField(
        max_length=20,
        choices=[
            ('Bronze', 'Bronze'),
            ('Silver', 'Silver'),
            ('Gold', 'Gold'),
            ('Platinum', 'Platinum'),
        ],
        default='Bronze',
    )
    validity = models.DateField(null=True, blank=True)
    wallet_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return self.user.username

    
from django.conf import settings
from django.db import models


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"

  # models.py
from django.db import models
from django.db import models

class ChatMessage(models.Model):
    SENDER_CHOICES = [
        ('user', 'User'),
        ('bot', 'Bot'),
        ('admin', 'Admin'),
    ]

    sender = models.CharField(max_length=10, choices=SENDER_CHOICES)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.message[:30]}"
    
    
from django.db import models

class SearchTerm(models.Model):
    term = models.CharField(max_length=100, unique=True)
    count = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.term


from django.db import models
from django.utils import timezone

class RiderNotification(models.Model):
    rider = models.ForeignKey('Rider', on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Notification for {self.rider.first_name}: {self.message[:30]}"
    
class CustomerNotification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.user.username} (Order #{self.order.id if self.order else 'N/A'})"
    
    
    from django.db import models

class InvoiceAssets(models.Model):
    logo = models.ImageField(upload_to='invoices/logo/', blank=True, null=True)
    stamp = models.ImageField(upload_to='invoices/stamp/', blank=True, null=True)
    signature = models.ImageField(upload_to='invoices/signature/', blank=True, null=True)

    def __str__(self):
        return "Invoice Assets"
    
    

from django.db.models.signals import post_save
from django.dispatch import receiver
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import json

@receiver(post_save, sender=Order)
def send_order_status_update(sender, instance, **kwargs):
    if instance.status in ['Delivered', 'Cancelled']:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            "support_orders",  # group name for support page
            {
                "type": "order_status_update",
                "order_id": instance.id,
                "status": instance.status,
                "updated_at": str(instance.updated_at),
            }
        )
        
     
    
class RiderReview(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    order = models.ForeignKey('Order', on_delete=models.CASCADE)
    rider_name = models.CharField(max_length=100, blank=True, null=True)
    rating = models.PositiveIntegerField(default=5)
    review = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rider Review by {self.user.username} for Order {self.order.id}"
    
    
from django.db import models

class Referral(models.Model):
    referrer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals_made')
    referred_user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='referral_used')
    is_successful = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.referrer.username} referred {self.referred_user.username}"



# shop/models.py
from django.db import models
from django.conf import settings
from django.utils import timezone

class RewardTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('EARNED', 'Earned'),
        ('REDEEMED', 'Redeemed'),
        ('DEDUCTED', 'Deducted'),
        ('REFERRAL', 'Referral Bonus'),
        ('REVIEW', 'Review Bonus'),
        ('SIGNUP', 'Signup Bonus'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reward_transactions")
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    points = models.IntegerField()
    description = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} - {self.transaction_type} ({self.points} pts)"
    
from django.conf import settings
from django.db import models




class SavedPaymentMethod(models.Model):
    PAYMENT_TYPES = [
        ('debit_card', 'Debit Card'),
        ('credit_card', 'Credit Card'),
        ('esewa', 'eSewa'),
        ('khalti', 'Khalti by IME'),
        ('fonepay', 'Fonepay'),
        ('connectips', 'Connect IPS'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_methods')
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPES)
    card_number = models.CharField(max_length=16, blank=True, null=True)
    expiry_date = models.CharField(max_length=7, blank=True, null=True)  # MM/YYYY
    name_on_card = models.CharField(max_length=100, blank=True, null=True)
    upi_id = models.CharField(max_length=50, blank=True, null=True)
    bank_account = models.CharField(max_length=50, blank=True, null=True)
    is_default = models.BooleanField(default=False)
    added_on = models.DateTimeField(auto_now_add=True)

    def masked_card(self):
        if self.card_number:
            return f"**** **** **** {self.card_number[-4:]}"
        return None

    def __str__(self):
        return f"{self.get_payment_type_display()} - {self.user.username}"





# shop/models.py
class ProductRecommendation(models.Model):
    base_product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='base_recommendations')
    recommended_product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='recommended_for')
    score = models.FloatField(default=0.0)  # 0 to 1 weight for AI suggestions

    def __str__(self):
        return f"{self.base_product.name} ➜ {self.recommended_product.name} ({self.score})"
    
from django.db import models
class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def add_amount(self, amount):
        """Add money to wallet."""
        if amount < 0:
            return  # avoid accidental negative add
        self.balance += amount
        self.save()

    def deduct_amount(self, amount):
        """Deduct money safely without allowing negative balance."""
        if amount < 0:
            return  # avoid wrong negative values

        # Prevent going below zero
        if self.balance - amount < 0:
            self.balance = 0
        else:
            self.balance -= amount

        self.save()

    def __str__(self):
        return f"{self.user.username} - ₹{self.balance}"


from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


class ProductView(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"View - {self.product.name}"


class AdminNotification(models.Model):
    title = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)

    def __str__(self):
        return self.title
    
    
from django.conf import settings
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class AdminRole(models.Model):
    name = models.CharField(max_length=255)
    allowed_models = models.JSONField(default=list)  # ["shop.Order", "shop.Product"]

    def __str__(self):
        return self.name


class AdminAccount(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.ForeignKey(AdminRole, on_delete=models.SET_NULL, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)  # NEW FIELD

    def __str__(self):
        return f"{self.user.username}"


from django.conf import settings
from django.db import models
class SubAdmin(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=20)
    role = models.ForeignKey("AdminRole", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.user.username
