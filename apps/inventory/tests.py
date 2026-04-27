from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Lot, Product, Warehouse
from .services import consume_product_fifo

User = get_user_model()


class FifoServiceTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Fruits")
        self.warehouse = Warehouse.objects.create(name="Main Warehouse", code="WH-01")
        self.product = Product.objects.create(
            name="Pommes",
            category=self.category,
            unit="kg",
            unit_price=Decimal("18.50"),
            alert_threshold=Decimal("5"),
        )
        self.old_lot = Lot.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=Decimal("10"),
            entry_date=timezone.now() - timedelta(days=5),
            expiration_date=timezone.now() + timedelta(days=2),
        )
        self.new_lot = Lot.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=Decimal("15"),
            entry_date=timezone.now() - timedelta(days=1),
            expiration_date=timezone.now() + timedelta(days=8),
        )

    def test_fifo_consumption_uses_oldest_lot_first(self):
        result = consume_product_fifo(self.product, Decimal("12"))
        self.old_lot.refresh_from_db()
        self.new_lot.refresh_from_db()

        self.assertEqual(self.old_lot.quantity, Decimal("0"))
        self.assertEqual(self.new_lot.quantity, Decimal("13"))
        self.assertEqual(result["allocations"][0]["lot_id"], self.old_lot.id)
        self.assertEqual(result["allocations"][1]["lot_id"], self.new_lot.id)

    def test_single_warehouse_rule_blocks_second_warehouse(self):
        with self.assertRaisesMessage(ValidationError, "FreshHub uses a single warehouse only."):
            Warehouse.objects.create(name="Second Warehouse", code="WH-02")


class InventoryApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name="Dairy")
        self.warehouse = Warehouse.objects.create(name="Cold Room", code="COLD")
        self.product = Product.objects.create(
            name="Lait",
            category=self.category,
            unit="L",
            unit_price=Decimal("9.90"),
            alert_threshold=Decimal("6"),
        )
        self.first_lot = Lot.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=Decimal("4"),
            entry_date=timezone.now() - timedelta(days=4),
            expiration_date=timezone.now() + timedelta(days=1),
        )
        self.second_lot = Lot.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=Decimal("7"),
            entry_date=timezone.now() - timedelta(days=2),
            expiration_date=timezone.now() + timedelta(days=5),
        )

    def test_products_endpoint_requires_authentication(self):
        response = self.client.get("/api/products/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_consume_endpoint_applies_fifo(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/api/products/{self.product.id}/consume/",
            {"quantity": "5", "reference": "TEST"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.first_lot.refresh_from_db()
        self.second_lot.refresh_from_db()
        self.assertEqual(self.first_lot.quantity, Decimal("0"))
        self.assertEqual(self.second_lot.quantity, Decimal("6"))



class SingleWarehouseApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="stockadmin",
            email="stockadmin@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name="Bakery")
        self.product = Product.objects.create(
            name="Farine",
            category=self.category,
            unit="kg",
            unit_price=Decimal("6.50"),
            alert_threshold=Decimal("4"),
        )

    def test_lot_creation_defaults_to_main_warehouse(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/api/lots/",
            {
                "product": self.product.id,
                "quantity": "3",
                "entry_date": (timezone.now() - timedelta(days=1)).isoformat(),
                "expiration_date": (timezone.now() + timedelta(days=4)).isoformat(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lot = Lot.objects.get(id=response.data["id"])
        self.assertEqual(lot.warehouse.code, Warehouse.DEFAULT_CODE)
