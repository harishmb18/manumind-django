from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.http import url_has_allowed_host_and_scheme

from app.forms import LoginForm, RegistrationForm


def _form_error(form):
    if form.non_field_errors():
        return form.non_field_errors()[0]
    for errors in form.errors.values():
        if errors:
            return errors[0]
    return None


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("auth:login")

    return render(
        request,
        "register.html",
        {"error": _form_error(form)},
        status=400 if request.method == "POST" and form.errors else 200,
    )


def login(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    next_url = request.GET.get("next") or request.POST.get("next") or ""
    form = LoginForm(request=request, data=request.POST or None)

    if request.method == "POST" and form.is_valid():
        auth_login(request, form.get_user())
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)

        return redirect(reverse("dashboard:home"))

    return render(
        request,
        "login.html",
        {
            "error": _form_error(form),
            "next": next_url,
        },
        status=400 if request.method == "POST" and form.errors else 200,
    )


def logout(request):
    auth_logout(request)
    return render(request, "logout.html")


urlpatterns = [
    path("register/", register, name="register"),
    path("login/", login, name="login"),
    path("logout/", logout, name="logout"),
]
