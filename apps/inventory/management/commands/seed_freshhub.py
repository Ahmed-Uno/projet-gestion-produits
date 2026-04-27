from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.inventory.models import Category, Lot, Product, StockMovement, Warehouse
from apps.operations.models import Notification
from apps.suppliers.models import Order, Supplier

User = get_user_model()


class Command(BaseCommand):
    help = "Seed FreshHub with demo users, products, one main warehouse, suppliers, and notifications."

    def handle(self, *args, **options):
        admin_user, _ = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@freshhub.local",
                "first_name": "Fresh",
                "last_name": "Admin",
                "role": User.Role.ADMIN,
            },
        )
        admin_user.role = User.Role.ADMIN
        admin_user.set_password("Admin@12345")
        admin_user.save()

        collaborator, _ = User.objects.get_or_create(
            username="collab",
            defaults={
                "email": "collab@freshhub.local",
                "first_name": "Stock",
                "last_name": "Manager",
                "role": User.Role.COLLABORATOR,
            },
        )
        collaborator.role = User.Role.COLLABORATOR
        collaborator.set_password("Collab@12345")
        collaborator.save()

        categories = {
            "Fruits": Category.objects.get_or_create(name="Fruits", defaults={"description": "Fresh seasonal fruits"})[0],
            "Dairy": Category.objects.get_or_create(name="Dairy", defaults={"description": "Milk and chilled products"})[0],
            "Dry Goods": Category.objects.get_or_create(name="Dry Goods", defaults={"description": "Shelf stable food"})[0],
        }

        warehouse = Warehouse.get_main_warehouse()
        warehouse.name = "Entrepot Principal"
        warehouse.code = "MAIN"
        warehouse.city = "Casablanca"
        warehouse.capacity = Decimal("1500")
        warehouse.address = "Zone logistique principale FreshHub"
        warehouse.save()

        suppliers = {
            "green": Supplier.objects.get_or_create(
                email="contact@greenvalley.ma",
                defaults={"name": "Green Valley", "contact_person": "Sofia Idrissi", "phone": "+212600000001", "lead_time_days": 2},
            )[0],
            "atlas": Supplier.objects.get_or_create(
                email="sales@atlasdairy.ma",
                defaults={"name": "Atlas Dairy", "contact_person": "Youssef Alaoui", "phone": "+212600000002", "lead_time_days": 3},
            )[0],
            "grain": Supplier.objects.get_or_create(
                email="ops@grainplus.ma",
                defaults={"name": "Grain Plus", "contact_person": "Meryem Chraibi", "phone": "+212600000003", "lead_time_days": 4},
            )[0],
        }

        products = {
            "Pommes": Product.objects.get_or_create(
                name="Pommes Gala",
                category=categories["Fruits"],
                defaults={
                    "unit": "kg",
                    "unit_price": Decimal("18.50"),
                    "alert_threshold": Decimal("25"),
                    "image_url": "https://images.unsplash.com/photo-1567306226416-28f0efdc88ce",
                    "description": "Apples sourced for cafeteria and retail supply.",
                },
            )[0],
            "Lait": Product.objects.get_or_create(
                name="Lait entier",
                category=categories["Dairy"],
                defaults={
                    "unit": "L",
                    "unit_price": Decimal("9.90"),
                    "alert_threshold": Decimal("40"),
                    "image_url": "https://images.unsplash.com/photo-1550583724-b2692b85b150",
                    "description": "Whole milk for daily operations.",
                },
            )[0],
            "Riz": Product.objects.get_or_create(
                name="Riz long grain",
                category=categories["Dry Goods"],
                defaults={
                    "unit": "kg",
                    "unit_price": Decimal("14.20"),
                    "alert_threshold": Decimal("60"),
                    "image_url": "https://images.unsplash.com/photo-1586201375761-83865001e31b",
                    "description": "Dry goods buffer stock for restaurant activity.",
                },
            )[0],
        }

        products["Pommes"].unit_price = Decimal("18.50")
        products["Pommes"].alert_threshold = Decimal("25")
        products["Pommes"].save(update_fields=["unit_price", "alert_threshold", "updated_at"])

        products["Lait"].unit_price = Decimal("9.90")
        products["Lait"].alert_threshold = Decimal("40")
        products["Lait"].save(update_fields=["unit_price", "alert_threshold", "updated_at"])

        products["Riz"].unit_price = Decimal("14.20")
        products["Riz"].alert_threshold = Decimal("60")
        products["Riz"].save(update_fields=["unit_price", "alert_threshold", "updated_at"])

        products["Pommes"].suppliers.set([suppliers["green"]])
        products["Lait"].suppliers.set([suppliers["atlas"]])
        products["Riz"].suppliers.set([suppliers["grain"], suppliers["green"]])

        seed_lots = [
            {
                "product": products["Pommes"],
                "warehouse": warehouse,
                "quantity": Decimal("30"),
                "entry_date": timezone.now() - timedelta(days=5),
                "expiration_date": timezone.now() + timedelta(days=2),
            },
            {
                "product": products["Pommes"],
                "warehouse": warehouse,
                "quantity": Decimal("18"),
                "entry_date": timezone.now() - timedelta(days=2),
                "expiration_date": timezone.now() + timedelta(days=5),
            },
            {
                "product": products["Lait"],
                "warehouse": warehouse,
                "quantity": Decimal("22"),
                "entry_date": timezone.now() - timedelta(days=3),
                "expiration_date": timezone.now() + timedelta(hours=36),
            },
            {
                "product": products["Riz"],
                "warehouse": warehouse,
                "quantity": Decimal("120"),
                "entry_date": timezone.now() - timedelta(days=10),
                "expiration_date": timezone.now() + timedelta(days=120),
            },
        ]

        for item in seed_lots:
            lot, created = Lot.objects.get_or_create(
                product=item["product"],
                warehouse=item["warehouse"],
                entry_date=item["entry_date"],
                expiration_date=item["expiration_date"],
                defaults={"quantity": item["quantity"]},
            )
            if created:
                StockMovement.objects.create(
                    product=lot.product,
                    lot=lot,
                    warehouse=lot.warehouse,
                    movement_type=StockMovement.MovementType.ENTRY,
                    quantity=lot.quantity,
                    reference=f"SEED:{lot.code}",
                    performed_by=admin_user,
                    notes="Seed data import",
                )

        order = Order.objects.get_or_create(
            supplier=suppliers["atlas"],
            product=products["Lait"],
            warehouse=warehouse,
            quantity=Decimal("60"),
            defaults={
                "ordered_by": admin_user,
                "status": Order.Status.SENT,
                "notes": "Automatic replenishment after low stock alert",
            },
        )[0]

        Notification.objects.get_or_create(
            kind=Notification.Kind.LOW_STOCK,
            product=products["Lait"],
            title="Stock faible pour Lait entier",
            defaults={
                "message": "Le stock du produit Lait entier approche du seuil d'alerte.",
                "level": Notification.Level.WARNING,
            },
        )
        Notification.objects.get_or_create(
            kind=Notification.Kind.ORDER,
            order=order,
            title=f"Commande {order.order_number} envoyee",
            defaults={
                "message": "La commande fournisseur a ete envoyee avec succes.",
                "level": Notification.Level.INFO,
            },
        )

        self.stdout.write(self.style.SUCCESS("FreshHub demo data seeded successfully."))
