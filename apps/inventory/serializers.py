from decimal import Decimal

from rest_framework import serializers

from apps.suppliers.models import Supplier

from .models import Category, Lot, Product, StockMovement, Warehouse


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = "__all__"


class ProductSerializer(serializers.ModelSerializer):
    current_stock = serializers.SerializerMethodField()
    stock_value = serializers.SerializerMethodField()
    category_name = serializers.CharField(source="category.name", read_only=True)
    supplier_details = serializers.SerializerMethodField()
    suppliers = serializers.PrimaryKeyRelatedField(queryset=Supplier.objects.filter(is_active=True), many=True, required=False)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "sku",
            "barcode",
            "category",
            "category_name",
            "unit",
            "unit_price",
            "alert_threshold",
            "image_url",
            "description",
            "is_active",
            "suppliers",
            "supplier_details",
            "current_stock",
            "stock_value",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "current_stock",
            "stock_value",
            "supplier_details",
            "category_name",
        )

    def get_supplier_details(self, obj):
        return [{"id": supplier.id, "name": supplier.name} for supplier in obj.suppliers.all()]

    def get_current_stock(self, obj):
        total_stock = getattr(obj, "total_stock", None)
        if total_stock is not None:
            return total_stock
        return obj.current_stock

    def get_stock_value(self, obj):
        current_stock = getattr(obj, "total_stock", None)
        if current_stock is None:
            current_stock = obj.current_stock
        return current_stock * obj.unit_price


class LotSerializer(serializers.ModelSerializer):
    warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all(), required=False)
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = Lot
        fields = (
            "id",
            "code",
            "product",
            "product_name",
            "warehouse",
            "warehouse_name",
            "quantity",
            "initial_quantity",
            "entry_date",
            "expiration_date",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "code", "initial_quantity", "created_at", "updated_at")

    def validate(self, attrs):
        entry_date = attrs.get("entry_date", getattr(self.instance, "entry_date", None))
        expiration_date = attrs.get("expiration_date", getattr(self.instance, "expiration_date", None))
        if entry_date and expiration_date and expiration_date <= entry_date:
            raise serializers.ValidationError("The expiration date must be later than the entry date.")
        return attrs

    def create(self, validated_data):
        validated_data.setdefault("warehouse", Warehouse.get_main_warehouse())
        lot = super().create(validated_data)
        StockMovement.objects.create(
            product=lot.product,
            lot=lot,
            warehouse=lot.warehouse,
            movement_type=StockMovement.MovementType.ENTRY,
            quantity=lot.quantity,
            reference=f"LOT:{lot.code}",
            performed_by=self.context["request"].user if self.context.get("request") else None,
            notes="Initial lot entry",
        )
        return lot

    def update(self, instance, validated_data):
        previous_quantity = instance.quantity
        lot = super().update(instance, validated_data)
        delta = Decimal(lot.quantity) - Decimal(previous_quantity)
        if delta != 0:
            StockMovement.objects.create(
                product=lot.product,
                lot=lot,
                warehouse=lot.warehouse,
                movement_type=StockMovement.MovementType.ADJUSTMENT,
                quantity=abs(delta),
                reference=f"LOT:{lot.code}",
                performed_by=self.context["request"].user if self.context.get("request") else None,
                notes="Manual quantity adjustment",
            )
        return lot


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    performed_by_name = serializers.CharField(source="performed_by.username", read_only=True)

    class Meta:
        model = StockMovement
        fields = (
            "id",
            "product",
            "product_name",
            "lot",
            "warehouse",
            "warehouse_name",
            "movement_type",
            "quantity",
            "reference",
            "notes",
            "performed_by",
            "performed_by_name",
            "occurred_at",
        )
        read_only_fields = fields


class ConsumeStockSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
