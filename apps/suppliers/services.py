from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from apps.common.emailing import send_html_email

from .models import Order


def send_order_email(order: Order) -> bool:
    if not order.supplier.email:
        return False

    context = {
        "order": order,
        "supplier": order.supplier,
        "product": order.product,
        "warehouse": order.warehouse,
    }
    subject = f"FreshHub Purchase Order {order.order_number}"
    text_body = (
        f"Bonjour {order.supplier.contact_person or order.supplier.name},\n\n"
        f"Veuillez preparer une commande de {order.quantity} {order.product.unit} "
        f"pour le produit {order.product.name}.\n"
        f"Entrepot cible: {order.warehouse.name}.\n\n"
        "Merci,\nFreshHub"
    )
    html_body = render_to_string("emails/order_email.html", context)
    sent = send_html_email(subject, text_body, [order.supplier.email], html_body=html_body)
    if sent:
        order.email_sent_at = timezone.now()
        if order.status == Order.Status.DRAFT:
            order.status = Order.Status.SENT
        order.save(update_fields=["email_sent_at", "status", "updated_at"])
    return bool(sent)


def queue_order_email(order: Order):
    from .tasks import send_order_email_task

    transaction.on_commit(lambda: send_order_email_task.delay(order.id))
