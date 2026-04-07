"""
Миграция для заполнения данными для тестирования через postman
"""

from datetime import timedelta
from decimal import Decimal

from django.db import migrations
from django.utils import timezone


def seed_postman_demo(apps, schema_editor):
    Category = apps.get_model("orders", "Category")
    ShopUser = apps.get_model("orders", "ShopUser")
    Good = apps.get_model("orders", "Good")
    PromoCode = apps.get_model("orders", "PromoCode")

    Category.objects.get_or_create(pk=1, defaults={"name": "Demo"})

    for uid in range(1, 5):
        ShopUser.objects.get_or_create(pk=uid)

    Good.objects.get_or_create(
        pk=1,
        defaults={
            "name": "Колбаса",
            "price": Decimal("100.00"),
            "category_id": 1,
            "excluded_from_promotions": False,
        },
    )

    PromoCode.objects.get_or_create(
        code="SUMMER2025",
        defaults={
            "discount_rate": Decimal("0.10"),
            "valid_until": timezone.now() + timedelta(days=365),
            "max_uses": None,
            "uses_count": 0,
            "category_id": None,
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_postman_demo, migrations.RunPython.noop),
    ]
