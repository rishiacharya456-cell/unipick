from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

FACE_API_KEY = os.getenv("FACE_API_KEY")
FACE_API_SECRET = os.getenv("FACE_API_SECRET")
FACIAL_API_URL = os.getenv("FACIAL_API_URL")

GOOGLE_API_KEY = "AIzaSyBoRC1pBimJM-WSP9v-ytvlFqOHpdhHtaA"



# Base directory for the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Secret Key and Debug settings (keep these values secure)
SECRET_KEY = 'GD2nwmqonmhKGa0Wbh5rlM0eVMcVjXEkd108Lk3MDPgNGa6c48rVE6bRgBYCGBznUyk'
DEBUG = True

# Allow hosts (for deployment, specify allowed hosts)
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    "daphne",
            # ✓ CORRECT
          # If using Grappelli, keep it ABOVE admin
    'django.contrib.admin',

    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'shop',
    'channels',
    'support',
    'Derma',
    'django_crontab',

    'django_otp',
    'django_otp.plugins.otp_static',
    'django_otp.plugins.otp_totp',
    'phonenumber_field',
    'two_factor',
]



MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',

    # 🔐 Required for Two-Factor Authentication
    'django_otp.middleware.OTPMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# URL configuration
ROOT_URLCONF = 'pickuni_backend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / "pickuni_backend" / "templates",
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',

                # Your existing context processors
                'shop.context_processors.cart_item_count',
                'shop.context_processors.popular_searches',

                # ✅ Add this line
                'shop.context_processors.admin_stats',
            ],
        },
    },
]





# Database configuration (use SQLite by default)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Custom User Model (ensure it's correctly defined in the 'shop' app)
AUTH_USER_MODEL = 'shop.User'  # Change this if you are using a different model

# Password validation settings
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Localization settings
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'     # Required for collectstatic

STATICFILES_DIRS = [
    BASE_DIR / 'static',                   # Your project-level static files
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Security settings (HTTPS, HSTS)
SECURE_HSTS_SECONDS = 31536000  # 1 year in seconds
SECURE_HSTS_INCLUDE_SUBDOMAINS = True  # Apply HSTS to subdomains
SECURE_HSTS_PRELOAD = True  # Allow your site to be included in the HSTS Preload List
SECURE_SSL_REDIRECT = False  # Set to True for production when using HTTPS

# Email settings for OTP or notifications
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'unipicknp@gmail.com'  # Your Gmail address
EMAIL_HOST_PASSWORD = 'igtq dvqs zyis ohfv'  # Your Gmail app password (not your regular Gmail password)

# Ensure you don't hardcode sensitive info like email and password in production
# Use environment variables or Django's settings for production securely.
# CSRF settings for local development
CSRF_TRUSTED_ORIGINS = [
    
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://192.168.1.100:8000",   # local network
    "https://*.ngrok.io",          # ngrok tunnel
    "https://yourdomain.com",      # production domain
]

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379/0",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    }
}


ASGI_APPLICATION = "pickuni_backend.asgi.application"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [("127.0.0.1", 6379)],
        },
    },
}





CSRF_COOKIE_SECURE = False   # allow over http (not https)
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_HTTPONLY = False # let browser JS read the cookie (optional for dev)


import os

FCM_SERVICE_ACCOUNT_FILE = r"C:\Users\rishi\OneDrive\Desktop\pickuni_backend\pickuni_backend\key\unipick.json"

FCM_DEFAULT_TOPIC = "all_users"


CELERY_BROKER_URL = "redis://127.0.0.1:6379/0"
CELERY_RESULT_BACKEND = "redis://127.0.0.1:6379/0"


CELERY_BEAT_SCHEDULE = {
    "check_wishlist_price_drop_every_6_hours": {
        "task": "shop.tasks.check_wishlist_price_drop",
        "schedule": 21600,  # 6 hours
    },
    "check_cart_price_drop_every_6_hours": {
        "task": "shop.tasks.check_cart_price_drop",
        "schedule": 21600,
    },
    "send_test_alerts_every_2_minutes": {  # ONLY FOR TESTING
        "task": "shop.tasks.send_test_alerts",
        "schedule": 120,
    }
}



STATICFILES_DIRS = [
    BASE_DIR / "static",
]



# ---------------------------------------
# FORCE LOGIN EVERY TIME (SESSION SECURITY)
# ---------------------------------------

# Logout when browser closes
SESSION_EXPIRE_AT_BROWSER_CLOSE = True  

# Auto logout after inactivity (in seconds)
# Example: 300 seconds = 5 minutes
SESSION_COOKIE_AGE = 300  

# Prevent session from being saved indefinitely
SESSION_SAVE_EVERY_REQUEST = False



LOGIN_URL = "two_factor:login"
LOGIN_REDIRECT_URL = "/admin/"
