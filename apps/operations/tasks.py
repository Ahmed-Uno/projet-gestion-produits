from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from .models import Report
from .services import generate_report, scan_inventory_alerts


@shared_task(name="apps.operations.tasks.scan_inventory_alerts")
def scan_inventory_alerts_task():
    return scan_inventory_alerts()


@shared_task(name="apps.operations.tasks.generate_weekly_digest")
def generate_weekly_digest():
    today = timezone.localdate()
    period_end = today
    period_start = today - timedelta(days=7)
    pdf_report = generate_report(
        period_start=period_start,
        period_end=period_end,
        report_format=Report.Format.PDF,
        kind=Report.Kind.WEEKLY,
    )
    xlsx_report = generate_report(
        period_start=period_start,
        period_end=period_end,
        report_format=Report.Format.XLSX,
        kind=Report.Kind.WEEKLY,
    )
    return {"pdf_report_id": pdf_report.id, "xlsx_report_id": xlsx_report.id}
