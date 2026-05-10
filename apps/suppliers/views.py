from django.db import transaction
from rest_framework import permissions, response, serializers, status, viewsets
from rest_framework.decorators import action

from apps.common.permissions import IsAuthenticatedAndActive
from apps.inventory.models import Warehouse

from .models import Order, Supplier
from .serializers import OrderSerializer, SupplierSerializer
from .services import OrderEmailDeliveryError, queue_order_email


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

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                order = serializer.save(
                    ordered_by=request.user,
                    warehouse=Warehouse.get_main_warehouse(),
                )
                delivery_details = queue_order_email(order)
        except OrderEmailDeliveryError as exc:
            raise serializers.ValidationError({"email": str(exc)})

        response_serializer = self.get_serializer(order)
        headers = self.get_success_headers(response_serializer.data)
        payload = dict(response_serializer.data)
        payload["email_delivery_mode"] = delivery_details["delivery_mode"]
        if delivery_details.get("mailto_url"):
            payload["mailto_url"] = delivery_details["mailto_url"]
        return response.Response(payload, status=status.HTTP_201_CREATED, headers=headers)

    def perform_update(self, serializer):
        serializer.save(warehouse=Warehouse.get_main_warehouse())

    @action(detail=True, methods=["post"], url_path="send-email")
    def send_email(self, request, pk=None):
        order = self.get_object()
        try:
            delivery_details = queue_order_email(order)
        except OrderEmailDeliveryError as exc:
            raise serializers.ValidationError({"email": str(exc)})
        payload = {
            "detail": "Order email processed successfully.",
            "delivery_mode": delivery_details["delivery_mode"],
        }
        if delivery_details.get("mailto_url"):
            payload["mailto_url"] = delivery_details["mailto_url"]
        return response.Response(
            payload,
            status=status.HTTP_202_ACCEPTED if delivery_details["delivery_mode"] == "async" else status.HTTP_200_OK,
        )
