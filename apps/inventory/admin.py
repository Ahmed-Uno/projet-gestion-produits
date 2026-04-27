from django.contrib import admin

from .models import Category, Lot, Product, StockMovement, Warehouse


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("name", "created_at")


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "city", "capacity", "is_active")
    search_fields = ("name", "code", "city")


class LotInline(admin.TabularInline):
    model = Lot
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "unit", "alert_threshold", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("name", "sku", "barcode")
    filter_horizontal = ("suppliers",)
    inlines = [LotInline]


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ("code", "product", "warehouse", "quantity", "entry_date", "expiration_date")
    list_filter = ("warehouse", "product__category")
    search_fields = ("code", "product__name")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("product", "movement_type", "quantity", "warehouse", "performed_by", "occurred_at")
    list_filter = ("movement_type", "warehouse")
    search_fields = ("product__name", "reference", "notes")
