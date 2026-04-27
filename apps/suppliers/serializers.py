from rest_framework import serializers

from apps.inventory.models import Warehouse

from .models import Order, Supplier


class SupplierSerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = (
            "id",
            "name",
            "contact_person",
            "email",
            "phone",
            "address",
            "lead_time_days",
            "is_active",
            "product_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "product_count", "created_at", "updated_at")

    def get_product_count(self, obj):
        return obj.products.count()


class OrderSerializer(serializers.ModelSerializer):
    warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all(), required=False)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    ordered_by_name = serializers.CharField(source="ordered_by.username", read_only=True)
    estimated_total = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "supplier",
            "supplier_name",
            "product",
            "product_name",
            "warehouse",
            "warehouse_name",
            "ordered_by",
            "ordered_by_name",
            "quantity",
            "expected_delivery",
            "status",
            "notes",
            "email_sent_at",
            "estimated_total",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "order_number",
            "ordered_by",
            "ordered_by_name",
            "email_sent_at",
            "estimated_total",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        supplier = attrs.get("supplier", getattr(self.instance, "supplier", None))
        product = attrs.get("product", getattr(self.instance, "product", None))
        quantity = attrs.get("quantity", getattr(self.instance, "quantity", None))
        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError({"quantity": "Order quantity must be greater than zero."})
        if supplier and product and not product.suppliers.filter(id=supplier.id).exists():
            raise serializers.ValidationError(
                {"supplier": "This supplier is not linked to the selected product."}
            )
        return attrs

    def get_estimated_total(self, obj):
        return obj.quantity * obj.product.unit_price
