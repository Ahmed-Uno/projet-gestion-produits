from django.db import models

from apps.common.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Kind(models.TextChoices):
        EXPIRATION = "EXPIRATION", "Expiration"
        LOW_STOCK = "LOW_STOCK", "Low Stock"
        ORDER = "ORDER", "Order"
        REPORT = "REPORT", "Report"

    class Level(models.TextChoices):
        INFO = "INFO", "Info"
        WARNING = "WARNING", "Warning"
        CRITICAL = "CRITICAL", "Critical"

    target_user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.INFO)
    title = models.CharField(max_length=200)
    message = models.TextField()
    product = models.ForeignKey(
        "inventory.Product",
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
    )
    lot = models.ForeignKey(
        "inventory.Lot",
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
    )
    order = models.ForeignKey(
        "suppliers.Order",
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
    )
    is_read = models.BooleanField(default=False)
    emailed_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.title


class Report(TimeStampedModel):
    class Kind(models.TextChoices):
        WEEKLY = "WEEKLY", "Weekly"
        ADHOC = "ADHOC", "Ad hoc"

    class Format(models.TextChoices):
        PDF = "PDF", "PDF"
        XLSX = "XLSX", "Excel"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        GENERATED = "GENERATED", "Generated"
        FAILED = "FAILED", "Failed"

    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.WEEKLY)
    format = models.CharField(max_length=10, choices=Format.choices, default=Format.PDF)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    period_start = models.DateField()
    period_end = models.DateField()
    file = models.FileField(upload_to="reports/%Y/%m/", blank=True)
    generated_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        related_name="reports",
        null=True,
        blank=True,
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.name} ({self.format})"
