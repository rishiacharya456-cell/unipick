import pyotp
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

@login_required
def totp_enroll(request):
    user = request.user
    profile = user.userprofile

    # If already enabled, skip to dashboard
    if profile.totp_enabled:
        return redirect("/admin/")

    # Create new secret if none exists
    if not profile.totp_secret:
        secret = pyotp.random_base32()
        profile.totp_secret = secret
        profile.save()
    else:
        secret = profile.totp_secret

    totp = pyotp.TOTP(secret)

    qr_uri = totp.provisioning_uri(
        name=user.username,
        issuer_name="UniPick Admin"
    )

    # When user submits 6-digit code
    if request.method == "POST":
        code = request.POST.get("code")

        if totp.verify(code):
            profile.totp_enabled = True
            profile.save()
            return redirect("/admin/totp/verify/")

        return render(request, "totp/totp_enroll.html", {
            "secret": secret,
            "qr_uri": qr_uri,
            "error": "Invalid code. Try again."
        })

    return render(request, "totp/totp_enroll.html", {
        "secret": secret,
        "qr_uri": qr_uri
    })
