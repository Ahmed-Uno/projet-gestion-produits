from rest_framework import permissions, response, status, viewsets
from rest_framework.decorators import action

from apps.common.permissions import IsAuthenticatedAndActive
from apps.inventory.models import Warehouse

from .models import Order, Supplier
from .serializers import OrderSerializer, SupplierSerializer
from .services import queue_order_email


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.prefetch_related("products").order_by("name")
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticatedAndActive]
    search_fields = ("name", "contact_person", "email")
    filterset_fields = ("is_active",)
    pagination_class = None


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.select_related("supplier", "product", "warehouse", "ordered_by")
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticatedAndActive]
    search_fields = ("order_number", "supplier__name", "product__name")
    filterset_fields = ("status", "supplier", "product")
    ordering_fields = ("created_at", "expected_delivery", "status")
    pagination_class = None

    def perform_create(self, serializer):
        order = serializer.save(
            ordered_by=self.request.user,
            warehouse=Warehouse.get_main_warehouse(),
        )
        queue_order_email(order)

    def perform_update(self, serializer):
        serializer.save(warehouse=Warehouse.get_main_warehouse())

    @action(detail=True, methods=["post"], url_path="send-email")
    def send_email(self, request, pk=None):
        order = self.get_object()
        queue_order_email(order)
        return response.Response(
            {"detail": "Order email queued successfully."},
            status=status.HTTP_202_ACCEPTED,
        )
