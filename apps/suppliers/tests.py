from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.inventory.models import Category, Product, Warehouse
from apps.operations.models import Notification

from .models import Order, Supplier

User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    ORDER_EMAIL_DELIVERY_MODE="sync",
)
class SupplierOrderEmailTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name="Epicerie")
        self.warehouse = Warehouse.objects.create(name="Depot Central", code="DEPOT")
        self.supplier = Supplier.objects.create(
            name="Atlas Foods",
            email="orders@atlasfoods.ma",
            contact_person="Sara Atlas",
        )
        self.product = Product.objects.create(
            name="Riz Basmati",
            category=self.category,
            unit="kg",
            unit_price=Decimal("18.00"),
            alert_threshold=Decimal("10"),
        )
        self.product.suppliers.add(self.supplier)
        self.client.force_authenticate(user=self.user)

    def test_creating_order_sends_email_and_creates_notification(self):
        response = self.client.post(
            "/api/orders/",
            {
                "supplier": self.supplier.id,
                "product": self.product.id,
                "quantity": "25",
                "status": Order.Status.DRAFT,
                "notes": "Besoin de reapprovisionnement rapide",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order = Order.objects.get(id=response.data["id"])
        self.assertEqual(response.data["email_delivery_mode"], "sync")
        self.assertEqual(order.status, Order.Status.SENT)
        self.assertIsNotNone(order.email_sent_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.supplier.email])
        self.assertIn(order.order_number, mail.outbox[0].subject)

        notification = Notification.objects.get(kind=Notification.Kind.ORDER, order=order)
        self.assertIn(self.supplier.email, notification.message)

    def test_manual_resend_updates_email_timestamp(self):
        order = Order.objects.create(
            supplier=self.supplier,
            product=self.product,
            warehouse=self.warehouse,
            ordered_by=self.user,
            quantity=Decimal("5"),
            status=Order.Status.CONFIRMED,
        )

        response = self.client.post(f"/api/orders/{order.id}/send-email/", format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(response.data["delivery_mode"], "sync")
        self.assertIsNotNone(order.email_sent_at)
        self.assertEqual(len(mail.outbox), 1)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    ORDER_EMAIL_DELIVERY_MODE="mailto",
)
class SupplierOrderMailtoTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name="Epicerie")
        self.warehouse = Warehouse.objects.create(name="Depot Central", code="DEPOT")
        self.supplier = Supplier.objects.create(
            name="Atlas Foods",
            email="orders@atlasfoods.ma",
            contact_person="Sara Atlas",
        )
        self.product = Product.objects.create(
            name="Riz Basmati",
            category=self.category,
            unit="kg",
            unit_price=Decimal("18.00"),
            alert_threshold=Decimal("10"),
        )
        self.product.suppliers.add(self.supplier)
        self.client.force_authenticate(user=self.user)

    def test_creating_order_returns_mailto_draft_without_sending_email(self):
        response = self.client.post(
            "/api/orders/",
            {
                "supplier": self.supplier.id,
                "product": self.product.id,
                "quantity": "25",
                "status": Order.Status.DRAFT,
                "notes": "Besoin de reapprovisionnement rapide",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order = Order.objects.get(id=response.data["id"])
        self.assertEqual(response.data["email_delivery_mode"], "mailto")
        self.assertTrue(response.data["mailto_url"].startswith(f"mailto:{self.supplier.email}"))
        self.assertEqual(order.status, Order.Status.DRAFT)
        self.assertIsNone(order.email_sent_at)
        self.assertEqual(len(mail.outbox), 0)

        notification = Notification.objects.get(kind=Notification.Kind.ORDER, order=order)
        self.assertIn("brouillon", notification.message.lower())

    def test_manual_email_action_returns_mailto_draft(self):
        order = Order.objects.create(
            supplier=self.supplier,
            product=self.product,
            warehouse=self.warehouse,
            ordered_by=self.user,
            quantity=Decimal("5"),
            status=Order.Status.CONFIRMED,
        )

        response = self.client.post(f"/api/orders/{order.id}/send-email/", format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(response.data["delivery_mode"], "mailto")
        self.assertTrue(response.data["mailto_url"].startswith(f"mailto:{self.supplier.email}"))
        self.assertIsNone(order.email_sent_at)
        self.assertEqual(len(mail.outbox), 0)
