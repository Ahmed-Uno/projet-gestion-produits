from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db.models import F, Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.common.emailing import send_html_email
from apps.inventory.models import Lot, Product, Warehouse
from apps.inventory.services import annotate_product_stock
from apps.suppliers.models import Order

from .models import Notification, Report

User = get_user_model()
ALERT_COOLDOWN = timedelta(hours=6)


def get_admin_emails():
    return list(
        User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_superuser=True), email__isnull=False)
        .exclude(email="")
        .values_list("email", flat=True)
    )


def create_notification_with_cooldown(
    *,
    kind,
    title,
    message,
    level,
    product=None,
    lot=None,
    order=None,
    metadata=None,
    send_email=False,
):
    cooldown_since = timezone.now() - ALERT_COOLDOWN
    existing = Notification.objects.filter(
        kind=kind,
        product=product,
        lot=lot,
        order=order,
        created_at__gte=cooldown_since,
    ).exists()
    if existing:
        return None

    notification = Notification.objects.create(
        kind=kind,
        title=title,
        message=message,
        level=level,
        product=product,
        lot=lot,
        order=order,
        metadata=metadata or {},
    )

    if send_email:
        recipients = get_admin_emails()
        if recipients:
            delivered = send_html_email(
                title,
                message,
                recipients,
                html_body=f"<p>{message}</p>",
            )
            if delivered:
                notification.emailed_at = timezone.now()
                notification.save(update_fields=["emailed_at", "updated_at"])
    return notification


def scan_inventory_alerts():
    now = timezone.now()
    expiring_limit = now + timedelta(hours=72)
    expiring_lots = (
        Lot.objects.select_related("product", "warehouse")
        .filter(quantity__gt=0, expiration_date__lte=expiring_limit, expiration_date__gte=now)
        .order_by("expiration_date")
    )
    expiration_alerts = 0

    for lot in expiring_lots:
        remaining_hours = max(0, int((lot.expiration_date - now).total_seconds() // 3600))
        notification = create_notification_with_cooldown(
            kind=Notification.Kind.EXPIRATION,
            title=f"DLC proche pour {lot.product.name}",
            message=(
                f"Le lot {lot.code} du produit {lot.product.name} dans l'entrepot {lot.warehouse.name} "
                f"expire dans environ {remaining_hours} heures."
            ),
            level=Notification.Level.CRITICAL if remaining_hours <= 48 else Notification.Level.WARNING,
            product=lot.product,
            lot=lot,
            metadata={"remaining_hours": remaining_hours},
            send_email=True,
        )
        expiration_alerts += int(notification is not None)

    low_stock_products = annotate_product_stock(Product.objects.filter(is_active=True)).filter(
        total_stock__lte=F("alert_threshold")
    )
    low_stock_alerts = 0
    for product in low_stock_products:
        notification = create_notification_with_cooldown(
            kind=Notification.Kind.LOW_STOCK,
            title=f"Stock faible pour {product.name}",
            message=(
                f"Le stock courant du produit {product.name} est de {product.total_stock} {product.unit}, "
                f"soit au-dessous du seuil d'alerte ({product.alert_threshold} {product.unit})."
            ),
            level=Notification.Level.WARNING,
            product=product,
            metadata={"current_stock": float(product.total_stock), "threshold": float(product.alert_threshold)},
            send_email=True,
        )
        low_stock_alerts += int(notification is not None)

    return {"expiration_alerts": expiration_alerts, "low_stock_alerts": low_stock_alerts}


def build_report_payload(period_start, period_end):
    period_end_inclusive = timezone.make_aware(
        datetime.combine(period_end, datetime.max.time()),
        timezone.get_current_timezone(),
    )
    period_start_aware = timezone.make_aware(
        datetime.combine(period_start, datetime.min.time()),
        timezone.get_current_timezone(),
    )

    products = annotate_product_stock(Product.objects.select_related("category").prefetch_related("suppliers"))
    low_stock = products.filter(total_stock__lte=F("alert_threshold"))
    expiring = Lot.objects.select_related("product", "warehouse").filter(
        quantity__gt=0,
        expiration_date__range=(period_start_aware, period_end_inclusive),
    )
    recent_orders = Order.objects.select_related("supplier", "product", "warehouse").filter(
        created_at__range=(period_start_aware, period_end_inclusive)
    )
    warehouses = Warehouse.objects.all().order_by("name")

    return {
        "summary": {
            "products": products.count(),
            "low_stock": low_stock.count(),
            "expiring_lots": expiring.count(),
            "orders": recent_orders.count(),
            "warehouses": warehouses.count(),
        },
        "low_stock": [
            {
                "name": product.name,
                "unit": product.unit,
                "alert_threshold": product.alert_threshold,
                "total_stock": product.total_stock,
                "unit_price": product.unit_price,
                "stock_value": product.total_stock * product.unit_price,
            }
            for product in low_stock
        ],
        "expiring": list(expiring.values("code", "product__name", "warehouse__name", "expiration_date", "quantity")),
        "orders": [
            {
                "order_number": order.order_number,
                "supplier__name": order.supplier.name,
                "product__name": order.product.name,
                "quantity": order.quantity,
                "status": order.status,
                "created_at": order.created_at,
                "unit_price": order.product.unit_price,
                "estimated_total": order.quantity * order.product.unit_price,
            }
            for order in recent_orders
        ],
    }


def _save_pdf_report(report: Report, payload):
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("FreshHub Weekly Report", styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"Periode: {report.period_start} au {report.period_end}", styles["Normal"]),
        Spacer(1, 12),
    ]

    summary_rows = [["Indicateur", "Valeur"]] + [[label, str(value)] for label, value in payload["summary"].items()]
    summary_table = Table(summary_rows, hAlign="LEFT")
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2ecc71")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([summary_table, Spacer(1, 18)])

    if payload["low_stock"]:
        story.append(Paragraph("Produits en stock faible", styles["Heading2"]))
        low_stock_rows = [["Produit", "Stock", "Seuil", "Prix", "Valeur", "Unite"]]
        for item in payload["low_stock"]:
            low_stock_rows.append(
                [
                    item["name"],
                    str(item["total_stock"]),
                    str(item["alert_threshold"]),
                    str(item["unit_price"]),
                    str(item["stock_value"]),
                    item["unit"],
                ]
            )
        table = Table(low_stock_rows, hAlign="LEFT")
        table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
        story.extend([table, Spacer(1, 18)])

    if payload["expiring"]:
        story.append(Paragraph("Lots proches de la DLC", styles["Heading2"]))
        expiring_rows = [["Lot", "Produit", "Entrepot", "DLC", "Quantite"]]
        for item in payload["expiring"]:
            expiring_rows.append(
                [
                    item["code"],
                    item["product__name"],
                    item["warehouse__name"],
                    str(item["expiration_date"]),
                    str(item["quantity"]),
                ]
            )
        table = Table(expiring_rows, hAlign="LEFT")
        table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
        story.append(table)

    document.build(story)
    filename = f"freshhub_{report.kind.lower()}_{report.period_start}_{report.period_end}.pdf"
    report.file.save(filename, ContentFile(buffer.getvalue()), save=False)


def _save_excel_report(report: Report, payload):
    workbook = Workbook()
    summary_sheet = workbook.active
    summary_sheet.title = "Summary"
    summary_sheet.append(["Metric", "Value"])
    for label, value in payload["summary"].items():
        summary_sheet.append([label, value])

    low_stock_sheet = workbook.create_sheet("Low Stock")
    low_stock_sheet.append(["Product", "Current Stock", "Threshold", "Unit Price", "Stock Value", "Unit"])
    for item in payload["low_stock"]:
        low_stock_sheet.append([item["name"], item["total_stock"], item["alert_threshold"], item["unit_price"], item["stock_value"], item["unit"]])

    expiring_sheet = workbook.create_sheet("Expiring Lots")
    expiring_sheet.append(["Lot", "Product", "Warehouse", "Expiration", "Quantity"])
    for item in payload["expiring"]:
        expiring_sheet.append(
            [item["code"], item["product__name"], item["warehouse__name"], str(item["expiration_date"]), item["quantity"]]
        )

    orders_sheet = workbook.create_sheet("Orders")
    orders_sheet.append(["Order", "Supplier", "Product", "Quantity", "Unit Price", "Estimated Total", "Status", "Created At"])
    for item in payload["orders"]:
        orders_sheet.append(
            [
                item["order_number"],
                item["supplier__name"],
                item["product__name"],
                item["quantity"],
                item["unit_price"],
                item["estimated_total"],
                item["status"],
                str(item["created_at"]),
            ]
        )

    buffer = BytesIO()
    workbook.save(buffer)
    filename = f"freshhub_{report.kind.lower()}_{report.period_start}_{report.period_end}.xlsx"
    report.file.save(filename, ContentFile(buffer.getvalue()), save=False)


def generate_report(*, period_start, period_end, generated_by=None, report_format="PDF", kind="WEEKLY"):
    report = Report.objects.create(
        name=f"FreshHub {kind.title()} Report",
        kind=kind,
        format=report_format,
        period_start=period_start,
        period_end=period_end,
        generated_by=generated_by,
        status=Report.Status.PENDING,
    )
    payload = build_report_payload(period_start, period_end)
    report.metadata = payload["summary"]

    try:
        if report_format == Report.Format.PDF:
            _save_pdf_report(report, payload)
        else:
            _save_excel_report(report, payload)
        report.status = Report.Status.GENERATED
        report.save(update_fields=["metadata", "file", "status", "updated_at"])
    except Exception as exc:
        report.status = Report.Status.FAILED
        report.metadata = {"error": str(exc)}
        report.save(update_fields=["metadata", "status", "updated_at"])
        raise

    create_notification_with_cooldown(
        kind=Notification.Kind.REPORT,
        title=f"Rapport {report.format} genere",
        message=f"Le rapport {report.name} est disponible pour la periode {report.period_start} - {report.period_end}.",
        level=Notification.Level.INFO,
        metadata={"report_id": report.id},
    )
    return report
