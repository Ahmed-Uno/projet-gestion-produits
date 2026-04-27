from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, DashboardSummaryAPIView, LotViewSet, ProductViewSet, StockMovementViewSet, WarehouseViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="categories")
router.register("warehouses", WarehouseViewSet, basename="warehouses")
router.register("products", ProductViewSet, basename="products")
router.register("lots", LotViewSet, basename="lots")
router.register("stock-movements", StockMovementViewSet, basename="stock-movements")

urlpatterns = [
    path("dashboard/summary/", DashboardSummaryAPIView.as_view(), name="dashboard-summary"),
    path("", include(router.urls)),
]
