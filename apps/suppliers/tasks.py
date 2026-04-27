from celery import shared_task

from .models import Order
from .services import send_order_email


@shared_task(name="apps.suppliers.tasks.send_order_email_task")
def send_order_email_task(order_id: int):
    order = Order.objects.select_related("supplier", "product", "warehouse").get(id=order_id)
    return send_order_email(order)
