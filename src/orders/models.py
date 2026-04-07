from django.db import models
from django.db.models import Q


class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self) -> str:
        return self.name


class ShopUser(models.Model):
    """Покупатель (отдельно от django.contrib.auth)."""

    class Meta:
        db_table = "shop_user"

    def __str__(self) -> str:
        return f"ShopUser({self.pk})"


class Good(models.Model):
    name = models.CharField(max_length=200, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="goods",
    )
    excluded_from_promotions = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=0),
                name="orders_good_price_gte_0",
            ),
        ]

    def __str__(self) -> str:
        return self.name or f"Good({self.pk})"


class PromoCode(models.Model):
    code = models.CharField(max_length=64, unique=True, db_index=True)
    discount_rate = models.DecimalField(max_digits=5, decimal_places=4)
    valid_until = models.DateTimeField()
    max_uses = models.PositiveIntegerField(null=True, blank=True)
    uses_count = models.PositiveIntegerField(default=0)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="promo_codes",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(discount_rate__gte=0) & Q(discount_rate__lte=1),
                name="orders_promo_discount_rate_range",
            ),
            models.CheckConstraint(
                condition=Q(max_uses__isnull=True) | Q(max_uses__gt=0),
                name="orders_promo_max_uses_gt_0",
            ),
        ]

    def __str__(self) -> str:
        return self.code


class PromoRedemption(models.Model):
    user = models.ForeignKey(
        ShopUser,
        on_delete=models.CASCADE,
        related_name="promo_redemptions",
    )
    promo = models.ForeignKey(
        PromoCode,
        on_delete=models.CASCADE,
        related_name="redemptions",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "promo"),
                name="orders_promo_once_per_user",
            ),
        ]


class Order(models.Model):
    user = models.ForeignKey(
        ShopUser,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    promo = models.ForeignKey(
        PromoCode,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="orders",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Order({self.pk})"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    good = models.ForeignKey(
        Good,
        on_delete=models.PROTECT,
        related_name="order_items",
    )
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_rate = models.DecimalField(max_digits=5, decimal_places=4)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("order", "good"),
                name="orders_order_item_unique_good",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="orders_order_item_unit_price_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(discount_rate__gte=0) & Q(discount_rate__lte=1),
                name="orders_order_item_discount_rate_range",
            ),
            models.CheckConstraint(
                condition=Q(line_total__gte=0),
                name="orders_order_item_line_total_gte_0",
            ),
        ]
