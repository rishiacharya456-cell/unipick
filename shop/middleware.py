from django.shortcuts import redirect
from django.urls import reverse

class ForceAdmin2FAMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only protect Django admin area
        if request.path.startswith('/admin/'):
            user = request.user
            
            if user.is_authenticated:
                # If user does NOT have a verified 2FA device
                if not hasattr(user, 'otp_device') or user.otp_device is None:
                    # Block access and force 2FA setup
                    return redirect(reverse('two_factor:setup'))

        return self.get_response(request)
