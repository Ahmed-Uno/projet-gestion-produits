from django.contrib import admin

from .models import Order, Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "email", "phone", "lead_time_days", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "contact_person", "email")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "supplier", "product", "warehouse", "quantity", "status", "email_sent_at")
    list_filter = ("status", "supplier")
    search_fields = ("order_number", "supplier__name", "product__name")
