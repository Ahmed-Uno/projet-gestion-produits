from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import NotificationViewSet, ReportViewSet

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notifications")
router.register("reports", ReportViewSet, basename="reports")

urlpatterns = [
    path("", include(router.urls)),
]
