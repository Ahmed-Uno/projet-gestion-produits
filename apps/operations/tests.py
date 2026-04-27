from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.inventory.models import Category, Lot, Product, Warehouse

from .models import Notification
from .services import scan_inventory_alerts

User = get_user_model()


class NotificationAlertTests(TestCase):
    def setUp(self):
        User.objects.create_user(
            username="supervisor",
            email="supervisor@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        category = Category.objects.create(name="Frozen")
        warehouse = Warehouse.objects.create(name="Freezer", code="FRZ-1")
        product = Product.objects.create(
            name="Poisson",
            category=category,
            unit="kg",
            unit_price=Decimal("42"),
            alert_threshold=Decimal("20"),
        )
        Lot.objects.create(
            product=product,
            warehouse=warehouse,
            quantity=Decimal("8"),
            entry_date=timezone.now() - timedelta(days=2),
            expiration_date=timezone.now() + timedelta(hours=24),
        )

    def test_alert_scan_respects_six_hour_cooldown(self):
        first_run = scan_inventory_alerts()
        second_run = scan_inventory_alerts()

        self.assertEqual(first_run["expiration_alerts"], 1)
        self.assertEqual(first_run["low_stock_alerts"], 1)
        self.assertEqual(second_run["expiration_alerts"], 0)
        self.assertEqual(second_run["low_stock_alerts"], 0)
        self.assertEqual(Notification.objects.count(), 2)
