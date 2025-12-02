from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from two_factor.utils import default_device

def custom_admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            device = default_device(user)

            request.session["preauth_user"] = user.username

            if device:
                # User already enabled 2FA → go to verification
                return redirect("two_factor:login")
            else:
                # User has no 2FA enabled yet → go to setup
                return redirect("two_factor:setup")

        return render(request, "admin/login.html", {"error": "Invalid login"})

    return render(request, "admin/login.html")
