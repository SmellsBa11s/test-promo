from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.utils import timezone

from src.logger import get_logger
from src.orders.models import (
    Good,
    Order,
    OrderItem,
    PromoCode,
    PromoRedemption,
    ShopUser,
)
from src.orders.schemas import (
    CreateOrderRequest,
    CreateOrderResponse,
    GoodIn,
    OrderGoodItemOut,
    OrderLine,
)
from src.service.exceptions import OrderServiceError

ZERO = Decimal("0")
ONE = Decimal("1")
MONEY_QUANT = Decimal("0.01")

logger = get_logger().bind(module="order_service")


def discount_to_str(rate: Decimal) -> str:
    if rate == ZERO:
        return "0"
    normalized = rate.normalize()
    text = format(normalized, "f").rstrip("0").rstrip(".")
    return text or "0"


class OrderService:
    def create_order(self, data: CreateOrderRequest) -> CreateOrderResponse:
        user = ShopUser.objects.filter(pk=data.user_id).first()
        if user is None:
            raise OrderServiceError("Пользователь не найден", 404)

        requested_goods = self._merge_goods(data.goods)
        goods_map = self._get_goods_map(requested_goods)

        logger.info(
            "order_create_start",
            user_id=data.user_id,
            promo_requested=bool(data.promo_code),
            line_count=len(requested_goods),
        )

        with transaction.atomic():
            promo = self._get_promo(data.promo_code) if data.promo_code else None
            if promo is not None:
                self._validate_promo(promo)
                if not self._promo_applies_to_any_line(
                    promo, requested_goods, goods_map
                ):
                    promo = None

            if promo is not None:
                self._reserve_promo_usage(promo.pk)

            items_payload, order_price, order_total, discount_str = self._build_lines(
                requested_goods,
                goods_map,
                promo,
            )
            order = self._persist_order(
                user_id=user.pk,
                promo_id=promo.pk if promo else None,
                items=items_payload,
            )

            if promo is not None:
                self._register_redemption(user_id=user.pk, promo_id=promo.pk)

        logger.info(
            "order_created",
            order_id=order.pk,
            user_id=user.pk,
            total=str(order_total),
            promo_applied=order.promo_id is not None,
        )

        return self._to_response(
            user.pk, order, items_payload, order_price, order_total, discount_str
        )

    def _merge_goods(self, goods: list[GoodIn]) -> list[GoodIn]:
        merged: dict[int, int] = {}
        for item in goods:
            merged[item.good_id] = merged.get(item.good_id, 0) + item.quantity
        return [
            GoodIn(good_id=good_id, quantity=quantity)
            for good_id, quantity in merged.items()
        ]

    def _get_goods_map(self, goods: list[GoodIn]) -> dict[int, Good]:
        good_ids = [item.good_id for item in goods]
        goods_map = {
            good.id: good
            for good in Good.objects.filter(id__in=good_ids).select_related("category")
        }
        missing_ids = [good_id for good_id in good_ids if good_id not in goods_map]
        if missing_ids:
            raise OrderServiceError("Не все товары найдены", 400)
        return goods_map

    def _get_promo(self, code: str) -> PromoCode:
        promo = (
            PromoCode.objects.filter(code=code)
            .only(
                "id",
                "code",
                "discount_rate",
                "valid_until",
                "category_id",
            )
            .first()
        )
        if promo is None:
            raise OrderServiceError("Промокод не найден", 400)
        return promo

    def _validate_promo(self, promo: PromoCode) -> None:
        if timezone.now() > promo.valid_until:
            raise OrderServiceError("Промокод просрочен", 400)

    def _reserve_promo_usage(self, promo_id: int) -> None:
        updated_rows = (
            PromoCode.objects.filter(pk=promo_id)
            .filter(Q(max_uses__isnull=True) | Q(uses_count__lt=F("max_uses")))
            .update(uses_count=F("uses_count") + 1)
        )
        if updated_rows == 0:
            raise OrderServiceError("Лимит использований промокода исчерпан", 400)

    def _register_redemption(self, *, user_id: int, promo_id: int) -> None:
        try:
            PromoRedemption.objects.create(user_id=user_id, promo_id=promo_id)
        except IntegrityError as exc:
            raise OrderServiceError(
                "Промокод уже использован этим пользователем", 400
            ) from exc

    def _persist_order(
        self,
        *,
        user_id: int,
        promo_id: int | None,
        items: list[OrderLine],
    ) -> Order:
        order = Order.objects.create(user_id=user_id, promo_id=promo_id)
        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    good_id=row["good_id"],
                    quantity=row["quantity"],
                    unit_price=row["unit_price"],
                    discount_rate=row["discount_rate"],
                    line_total=row["line_total"],
                )
                for row in items
            ]
        )
        return order

    def _promo_applies_to_any_line(
        self,
        promo: PromoCode,
        goods_req: list[GoodIn],
        goods_map: dict[int, Good],
    ) -> bool:
        for item in goods_req:
            if self._line_discount_rate(promo, goods_map[item.good_id]) > ZERO:
                return True
        return False

    def _line_discount_rate(self, promo: PromoCode | None, good: Good) -> Decimal:
        if promo is None:
            return ZERO
        if good.excluded_from_promotions:
            return ZERO
        if promo.category_id and good.category_id != promo.category_id:
            return ZERO
        return promo.discount_rate

    def _build_lines(
        self,
        goods_req: list[GoodIn],
        goods_map: dict[int, Good],
        promo: PromoCode | None,
    ) -> tuple[list[OrderLine], Decimal, Decimal, str]:
        rows: list[OrderLine] = []
        subtotal = ZERO
        running_total = ZERO
        for item in goods_req:
            g = goods_map[item.good_id]
            rate = self._line_discount_rate(promo, g)
            unit = g.price
            line_base = unit * item.quantity
            line_total = (line_base * (ONE - rate)).quantize(MONEY_QUANT)
            subtotal += line_base
            running_total += line_total
            rows.append(
                {
                    "good_id": g.pk,
                    "quantity": item.quantity,
                    "unit_price": unit,
                    "discount_rate": rate,
                    "line_total": line_total,
                }
            )
        discount_str = discount_to_str(promo.discount_rate) if promo else "0"
        return rows, subtotal, running_total, discount_str

    def _to_response(
        self,
        user_id: int,
        order: Order,
        items_payload: list[OrderLine],
        order_price: Decimal,
        order_total: Decimal,
        discount_str: str,
    ) -> CreateOrderResponse:
        return CreateOrderResponse(
            user_id=user_id,
            order_id=order.pk,
            goods=[
                OrderGoodItemOut(
                    good_id=r["good_id"],
                    quantity=r["quantity"],
                    price=r["unit_price"],
                    discount=discount_to_str(r["discount_rate"]),
                    total=r["line_total"],
                )
                for r in items_payload
            ],
            price=order_price,
            discount=discount_str,
            total=order_total,
        )
