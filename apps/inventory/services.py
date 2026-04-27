from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone
from rest_framework import serializers

from .models import Lot, Product, StockMovement, Warehouse


def annotate_product_stock(queryset):
    return queryset.annotate(
        total_stock=Coalesce(
            Sum("lots__quantity", filter=Q(lots__quantity__gt=0)),
            Value(Decimal("0")),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        )
    )


@transaction.atomic
def consume_product_fifo(product: Product, quantity: Decimal, user=None, reference: str = "", notes: str = "") -> dict[str, Any]:
    if quantity <= 0:
        raise serializers.ValidationError({"quantity": "Quantity must be greater than zero."})

    lots = (
        Lot.objects.select_for_update()
        .filter(product=product, quantity__gt=0)
        .order_by("entry_date", "expiration_date", "id")
    )
    available = lots.aggregate(total=Coalesce(Sum("quantity"), Value(Decimal("0"))))["total"]

    if available < quantity:
        raise serializers.ValidationError(
            {"quantity": f"Insufficient stock. Available quantity for {product.name}: {available} {product.unit}."}
        )

    remaining = Decimal(quantity)
    allocations = []

    for lot in lots:
        if remaining <= 0:
            break

        consumed = min(lot.quantity, remaining)
        lot.quantity -= consumed
        lot.save(update_fields=["quantity", "updated_at"])
        StockMovement.objects.create(
            product=product,
            lot=lot,
            warehouse=lot.warehouse,
            movement_type=StockMovement.MovementType.CONSUMPTION,
            quantity=consumed,
            reference=reference,
            notes=notes,
            performed_by=user,
        )
        allocations.append(
            {
                "lot_id": lot.id,
                "lot_code": lot.code,
                "warehouse": lot.warehouse.name,
                "consumed_quantity": consumed,
            }
        )
        remaining -= consumed

    return {
        "product_id": product.id,
        "product_name": product.name,
        "requested_quantity": quantity,
        "allocations": allocations,
        "remaining_stock": product.current_stock,
    }


def build_dashboard_metrics():
    products = annotate_product_stock(Product.objects.select_related("category"))
    low_stock_products = products.filter(total_stock__lte=F("alert_threshold"))
    inventory_value = sum((product.total_stock or Decimal("0")) * product.unit_price for product in products)
    warehouse = Warehouse.get_main_warehouse()

    stock_per_category = (
        Lot.objects.filter(quantity__gt=0)
        .values("product__category__name")
        .annotate(total=Coalesce(Sum("quantity"), Value(Decimal("0"))))
        .order_by("product__category__name")
    )

    evolution_queryset = (
        StockMovement.objects.annotate(day=TruncDate("occurred_at"))
        .values("day", "movement_type")
        .annotate(total=Coalesce(Sum("quantity"), Value(Decimal("0"))))
        .order_by("day")
    )

    day_buckets = defaultdict(lambda: {"entry": Decimal("0"), "consumption": Decimal("0"), "adjustment": Decimal("0")})
    for row in evolution_queryset:
        bucket = day_buckets[row["day"]]
        movement_type = row["movement_type"].lower()
        bucket[movement_type] = row["total"]

    evolution = [
        {
            "day": str(day),
            "entry": float(values["entry"]),
            "consumption": float(values["consumption"]),
            "adjustment": float(values["adjustment"]),
        }
        for day, values in sorted(day_buckets.items())
    ]

    expiring_threshold = timezone.now() + timedelta(hours=72)
    expiring_soon_count = Lot.objects.filter(
        quantity__gt=0,
        expiration_date__gte=timezone.now(),
        expiration_date__lte=expiring_threshold,
    ).count()

    return {
        "total_products": products.count(),
        "low_stock_count": low_stock_products.count(),
        "expiring_soon_count": expiring_soon_count,
        "warehouse_name": warehouse.name,
        "inventory_value": float(inventory_value),
        "stock_per_category": [
            {"label": row["product__category__name"], "value": float(row["total"] or 0)}
            for row in stock_per_category
        ],
        "stock_evolution": evolution,
    }
