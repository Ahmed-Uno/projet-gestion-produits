from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    FreshHubTokenRefreshView,
    FreshHubTokenView,
    LogoutAPIView,
    ProfileAPIView,
    RegisterAPIView,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="users")

urlpatterns = [
    path("register/", RegisterAPIView.as_view(), name="auth-register"),
    path("login/", FreshHubTokenView.as_view(), name="token_obtain_pair"),
    path("refresh/", FreshHubTokenRefreshView.as_view(), name="token_refresh"),
    path("me/", ProfileAPIView.as_view(), name="auth-profile"),
    path("logout/", LogoutAPIView.as_view(), name="auth-logout"),
    path("", include(router.urls)),
]
