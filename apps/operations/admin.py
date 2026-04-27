from django.contrib import admin

from .models import Notification, Report


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "level", "target_user", "is_read", "emailed_at", "created_at")
    list_filter = ("kind", "level", "is_read")
    search_fields = ("title", "message", "product__name", "lot__code")


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "format", "status", "period_start", "period_end", "created_at")
    list_filter = ("kind", "format", "status")
    search_fields = ("name",)
