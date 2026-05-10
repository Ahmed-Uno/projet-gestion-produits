from django.conf import settings
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone
from urllib.parse import quote

from apps.common.emailing import send_html_email

from .models import Order


class OrderEmailDeliveryError(Exception):
    pass


def _create_order_notification(order: Order, *, level: str, message: str):
    from apps.operations.models import Notification
    from apps.operations.services import create_notification_with_cooldown

    create_notification_with_cooldown(
        kind=Notification.Kind.ORDER,
        title=f"Commande {order.order_number}",
        message=message,
        level=level,
        order=order,
        product=order.product,
        metadata={"supplier_email": order.supplier.email, "order_id": order.id},
    )


def build_order_email_content(order: Order) -> dict[str, str]:
    if not order.supplier.email:
        raise OrderEmailDeliveryError("Le fournisseur selectionne ne possede pas d'adresse email.")

    subject = f"FreshHub Purchase Order {order.order_number}"
    text_body = (
        f"Bonjour {order.supplier.contact_person or order.supplier.name},\n\n"
        f"Veuillez preparer une commande de {order.quantity} {order.product.unit} "
        f"pour le produit {order.product.name}.\n"
        f"Entrepot cible: {order.warehouse.name}.\n\n"
        "Merci,\nFreshHub"
    )
    context = {
        "order": order,
        "supplier": order.supplier,
        "product": order.product,
        "warehouse": order.warehouse,
    }
    html_body = render_to_string("emails/order_email.html", context)
    return {
        "subject": subject,
        "text_body": text_body,
        "html_body": html_body,
    }


def build_order_mailto_url(order: Order) -> str:
    email_content = build_order_email_content(order)
    encoded_recipient = quote(order.supplier.email, safe="@")
    encoded_subject = quote(email_content["subject"])
    encoded_body = quote(email_content["text_body"])
    return f"mailto:{encoded_recipient}?subject={encoded_subject}&body={encoded_body}"


def prepare_order_email_draft(order: Order) -> dict[str, str]:
    mailto_url = build_order_mailto_url(order)
    _create_order_notification(
        order,
        level="INFO",
        message=f"Le brouillon d'email pour la commande {order.order_number} est pret pour {order.supplier.email}.",
    )
    return {
        "delivery_mode": "mailto",
        "mailto_url": mailto_url,
    }


def send_order_email(order: Order, *, fail_silently: bool = False) -> bool:
    email_content = build_order_email_content(order)
    try:
        sent = send_html_email(
            email_content["subject"],
            email_content["text_body"],
            [order.supplier.email],
            html_body=email_content["html_body"],
            fail_silently=fail_silently,
        )
    except Exception as exc:
        raise OrderEmailDeliveryError(
            f"Echec d'envoi vers {order.supplier.email}. Verifiez la configuration SMTP."
        ) from exc

    if not sent:
        raise OrderEmailDeliveryError(
            f"L'email de commande n'a pas pu etre envoye vers {order.supplier.email}. Verifiez la configuration email."
        )

    if sent:
        order.email_sent_at = timezone.now()
        if order.status == Order.Status.DRAFT:
            order.status = Order.Status.SENT
        order.save(update_fields=["email_sent_at", "status", "updated_at"])
        _create_order_notification(
            order,
            level="INFO",
            message=f"Le bon de commande a ete envoye avec succes a {order.supplier.email}.",
        )
    return bool(sent)


def queue_order_email(order: Order):
    delivery_mode = getattr(settings, "ORDER_EMAIL_DELIVERY_MODE", "mailto").lower()

    if delivery_mode == "mailto":
        return prepare_order_email_draft(order)

    if delivery_mode != "async":
        send_order_email(order, fail_silently=False)
        return {
            "delivery_mode": "sync",
            "mailto_url": build_order_mailto_url(order),
        }

    from .tasks import send_order_email_task

    transaction.on_commit(lambda: send_order_email_task.delay(order.id))
    return {
        "delivery_mode": "async",
        "mailto_url": build_order_mailto_url(order),
    }
