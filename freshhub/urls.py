from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import web_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", web_views.dashboard_view, name="dashboard"),
    path("login/", web_views.login_view, name="login"),
    path("register/", web_views.register_view, name="register"),
    path("products/", web_views.products_view, name="products-page"),
    path("suppliers/", web_views.suppliers_view, name="suppliers-page"),
    path("reports/", web_views.reports_view, name="reports-page"),
    path("users/", web_views.users_view, name="users-page"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("apps.inventory.urls")),
    path("api/", include("apps.suppliers.urls")),
    path("api/", include("apps.operations.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
