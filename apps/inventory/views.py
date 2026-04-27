from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action
from rest_framework.views import APIView

from apps.common.permissions import IsAdminOrReadOnlyRole, IsAuthenticatedAndActive

from .models import Category, Lot, Product, StockMovement, Warehouse
from .serializers import (
    CategorySerializer,
    ConsumeStockSerializer,
    LotSerializer,
    ProductSerializer,
    StockMovementSerializer,
    WarehouseSerializer,
)
from .services import annotate_product_stock, build_dashboard_metrics, consume_product_fifo


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnlyRole]
    search_fields = ("name",)
    pagination_class = None


class WarehouseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    permission_classes = [IsAdminOrReadOnlyRole]
    search_fields = ("name", "code", "city")
    pagination_class = None


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticatedAndActive]
    search_fields = ("name", "sku", "barcode", "category__name")
    filterset_fields = ("category", "is_active", "suppliers")
    ordering_fields = ("name", "created_at", "updated_at")
    pagination_class = None

    def get_queryset(self):
        return annotate_product_stock(
            Product.objects.select_related("category").prefetch_related("suppliers")
        ).order_by("name")

    @action(detail=True, methods=["post"], url_path="consume")
    def consume(self, request, pk=None):
        product = self.get_object()
        serializer = ConsumeStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = consume_product_fifo(
            product=product,
            quantity=serializer.validated_data["quantity"],
            user=request.user,
            reference=serializer.validated_data.get("reference", ""),
            notes=serializer.validated_data.get("notes", ""),
        )
        return response.Response(result, status=status.HTTP_200_OK)


class LotViewSet(viewsets.ModelViewSet):
    queryset = Lot.objects.select_related("product", "warehouse").order_by("entry_date", "expiration_date", "id")
    serializer_class = LotSerializer
    permission_classes = [IsAuthenticatedAndActive]
    search_fields = ("code", "product__name", "warehouse__name")
    filterset_fields = ("product",)
    ordering_fields = ("entry_date", "expiration_date", "quantity", "created_at")
    pagination_class = None


class StockMovementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockMovement.objects.select_related("product", "lot", "warehouse", "performed_by")
    serializer_class = StockMovementSerializer
    permission_classes = [IsAuthenticatedAndActive]
    search_fields = ("product__name", "reference", "notes")
    filterset_fields = ("movement_type", "product")
    pagination_class = None


class DashboardSummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return response.Response(build_dashboard_metrics())
