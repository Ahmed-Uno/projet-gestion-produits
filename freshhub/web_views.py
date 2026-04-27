from django.shortcuts import render


def login_view(request):
    return render(request, "auth/login.html")


def register_view(request):
    return render(request, "auth/register.html")


def dashboard_view(request):
    return render(request, "dashboard.html")


def products_view(request):
    return render(request, "products.html")


def suppliers_view(request):
    return render(request, "suppliers.html")


def reports_view(request):
    return render(request, "reports.html")


def users_view(request):
    return render(request, "users.html")
