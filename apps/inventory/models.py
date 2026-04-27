import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum

from apps.common.models import TimeStampedModel


class Category(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Warehouse(TimeStampedModel):
    DEFAULT_NAME = "Entrepot Principal"
    DEFAULT_CODE = "MAIN"

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, unique=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    capacity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return f"{self.name} ({self.code})"

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.pk:
            return
        if Warehouse.objects.exists():
            raise ValidationError("FreshHub uses a single warehouse only.")

    @classmethod
    def get_main_warehouse(cls):
        warehouse = cls.objects.order_by("id").first()
        if warehouse:
            return warehouse
        return cls.objects.create(
            name=cls.DEFAULT_NAME,
            code=cls.DEFAULT_CODE,
            city="Casablanca",
            capacity=Decimal("0"),
            is_active=True,
        )


class Product(TimeStampedModel):
    name = models.CharField(max_length=150)
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True)
    barcode = models.CharField(max_length=50, unique=True, blank=True, null=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    unit = models.CharField(max_length=20)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    alert_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    image_url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    suppliers = models.ManyToManyField("suppliers.Supplier", related_name="products", blank=True)

    class Meta:
        ordering = ("name",)
        unique_together = ("name", "category")

    def __str__(self):
        return self.name

    @property
    def current_stock(self):
        return self.lots.filter(quantity__gt=0).aggregate(total=Sum("quantity"))["total"] or Decimal("0")

    @property
    def is_low_stock(self):
        return self.current_stock <= self.alert_threshold

    @property
    def stock_value(self):
        return self.current_stock * self.unit_price


class Lot(TimeStampedModel):
    code = models.CharField(max_length=60, unique=True, blank=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="lots")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="lots")
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    initial_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    entry_date = models.DateTimeField()
    expiration_date = models.DateTimeField()

    class Meta:
        ordering = ("entry_date", "expiration_date", "id")

    def clean(self):
        if self.expiration_date <= self.entry_date:
            raise ValidationError("The expiration date must be later than the entry date.")
        if self.quantity < 0:
            raise ValidationError("Quantity cannot be negative.")

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = f"LOT-{uuid.uuid4().hex[:10].upper()}"
        if not self.initial_quantity:
            self.initial_quantity = self.quantity
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} - {self.code}"


class StockMovement(TimeStampedModel):
    class MovementType(models.TextChoices):
        ENTRY = "ENTRY", "Entry"
        CONSUMPTION = "CONSUMPTION", "Consumption"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock_movements")
    lot = models.ForeignKey(Lot, on_delete=models.SET_NULL, related_name="movements", null=True, blank=True)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, related_name="stock_movements", null=True, blank=True)
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        related_name="stock_movements",
        null=True,
        blank=True,
    )
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-occurred_at",)

    def __str__(self):
        return f"{self.product.name} - {self.movement_type} ({self.quantity})"
