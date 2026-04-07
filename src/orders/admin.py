from django.contrib import admin

from src.orders.models import (
    Category,
    Good,
    Order,
    OrderItem,
    PromoCode,
    PromoRedemption,
    ShopUser,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")


@admin.register(ShopUser)
class ShopUserAdmin(admin.ModelAdmin):
    list_display = ("id",)


@admin.register(Good)
class GoodAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "category", "excluded_from_promotions")


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "code",
        "discount_rate",
        "valid_until",
        "max_uses",
        "uses_count",
        "category",
    )


@admin.register(PromoRedemption)
class PromoRedemptionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "promo")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "promo", "created_at")
    inlines = (OrderItemInline,)
