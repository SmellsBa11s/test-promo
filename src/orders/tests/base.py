from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from src.orders.models import Category, Good, PromoCode, ShopUser


class OrdersBaseTestCase(TestCase):
    def setUp(self) -> None:
        super().setUp()
        self.user = ShopUser.objects.create()
        self.category_food = Category.objects.create(name="Food")
        self.category_tech = Category.objects.create(name="Tech")
        self.apple = Good.objects.create(
            name="Apple",
            price=Decimal("100.00"),
            category=self.category_food,
        )
        self.tv = Good.objects.create(
            name="TV",
            price=Decimal("200.00"),
            category=self.category_tech,
        )
        self.excluded_good = Good.objects.create(
            name="Service plan",
            price=Decimal("50.00"),
            category=self.category_food,
            excluded_from_promotions=True,
        )

    def create_promo(
        self,
        *,
        code: str = "SAVE10",
        discount_rate: Decimal = Decimal("0.10"),
        category: Category | None = None,
        max_uses: int | None = None,
        uses_count: int = 0,
        expires_in_hours: int = 24,
    ) -> PromoCode:
        return PromoCode.objects.create(
            code=code,
            discount_rate=discount_rate,
            valid_until=timezone.now() + timedelta(hours=expires_in_hours),
            category=category,
            max_uses=max_uses,
            uses_count=uses_count,
        )
