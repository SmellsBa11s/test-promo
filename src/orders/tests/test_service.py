from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from src.orders.models import Order, OrderItem, PromoRedemption, ShopUser
from src.orders.schemas import CreateOrderRequest
from src.orders.tests.base import OrdersBaseTestCase
from src.service.exceptions import OrderServiceError
from src.service.impl.order_service import OrderService, discount_to_str


class OrderServiceTests(OrdersBaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = OrderService()

    def _request(self, **overrides: object) -> CreateOrderRequest:
        payload: dict[str, object] = {
            "user_id": self.user.pk,
            "goods": [{"good_id": self.apple.pk, "quantity": 2}],
        }
        payload.update(overrides)
        return CreateOrderRequest.model_validate(payload)

    def test_discount_to_str_should_trim_trailing_zeros(self) -> None:
        self.assertEqual(discount_to_str(Decimal("0.1000")), "0.1")
        self.assertEqual(discount_to_str(Decimal("0")), "0")

    def test_create_order_without_promo(self) -> None:
        result = self.service.create_order(self._request())

        self.assertEqual(result.user_id, self.user.pk)
        self.assertEqual(result.price, Decimal("200.00"))
        self.assertEqual(result.total, Decimal("200.00"))
        self.assertEqual(result.discount, "0")
        self.assertEqual(len(result.goods), 1)
        self.assertEqual(result.goods[0].discount, "0")
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)

    def test_create_order_should_merge_same_good_positions(self) -> None:
        request = self._request(
            goods=[
                {"good_id": self.apple.pk, "quantity": 1},
                {"good_id": self.apple.pk, "quantity": 4},
            ]
        )

        result = self.service.create_order(request)
        order_item = OrderItem.objects.get(
            order_id=result.order_id, good_id=self.apple.pk
        )

        self.assertEqual(len(result.goods), 1)
        self.assertEqual(result.goods[0].quantity, 5)
        self.assertEqual(order_item.quantity, 5)
        self.assertEqual(result.total, Decimal("500.00"))

    def test_create_order_with_category_promo_should_discount_only_matching_items(
        self,
    ) -> None:
        promo = self.create_promo(category=self.category_food)
        request = self._request(
            goods=[
                {"good_id": self.apple.pk, "quantity": 1},
                {"good_id": self.tv.pk, "quantity": 1},
                {"good_id": self.excluded_good.pk, "quantity": 1},
            ],
            promo_code=promo.code,
        )

        result = self.service.create_order(request)
        item_by_good_id = {item.good_id: item for item in result.goods}

        self.assertEqual(result.price, Decimal("350.00"))
        self.assertEqual(result.total, Decimal("340.00"))
        self.assertEqual(result.discount, "0.1")
        self.assertEqual(item_by_good_id[self.apple.pk].total, Decimal("90.00"))
        self.assertEqual(item_by_good_id[self.tv.pk].total, Decimal("200.00"))
        self.assertEqual(item_by_good_id[self.excluded_good.pk].total, Decimal("50.00"))
        self.assertEqual(PromoRedemption.objects.count(), 1)

    def test_create_order_when_no_line_matches_promo_should_not_use_promo(self) -> None:
        promo = self.create_promo(code="FOODONLY", category=self.category_food)
        request = self._request(
            goods=[{"good_id": self.tv.pk, "quantity": 1}],
            promo_code=promo.code,
        )

        result = self.service.create_order(request)
        order = Order.objects.get(pk=result.order_id)

        self.assertEqual(result.total, Decimal("200.00"))
        self.assertEqual(result.discount, "0")
        self.assertEqual(result.goods[0].discount, "0")
        self.assertIsNone(order.promo_id)
        self.assertEqual(PromoRedemption.objects.count(), 0)
        promo.refresh_from_db()
        self.assertEqual(promo.uses_count, 0)

    def test_create_order_when_all_goods_excluded_should_not_use_promo(self) -> None:
        promo = self.create_promo(code="WONTAPPLY")
        request = self._request(
            goods=[{"good_id": self.excluded_good.pk, "quantity": 2}],
            promo_code=promo.code,
        )

        result = self.service.create_order(request)
        order = Order.objects.get(pk=result.order_id)

        self.assertEqual(result.total, Decimal("100.00"))
        self.assertEqual(result.discount, "0")
        self.assertIsNone(order.promo_id)
        self.assertEqual(PromoRedemption.objects.count(), 0)

    def test_create_order_when_promo_exhausted_but_cart_ineligible_should_succeed(
        self,
    ) -> None:
        promo = self.create_promo(
            code="LIMIT",
            category=self.category_food,
            max_uses=1,
            uses_count=1,
        )
        request = self._request(
            goods=[{"good_id": self.tv.pk, "quantity": 1}],
            promo_code=promo.code,
        )

        result = self.service.create_order(request)

        self.assertEqual(result.total, Decimal("200.00"))
        self.assertEqual(result.discount, "0")
        promo.refresh_from_db()
        self.assertEqual(promo.uses_count, 1)

    def test_create_order_when_user_already_redeemed_but_ineligible_cart_should_succeed(
        self,
    ) -> None:
        promo = self.create_promo(category=self.category_food)
        PromoRedemption.objects.create(user=self.user, promo=promo)
        request = self._request(
            goods=[{"good_id": self.tv.pk, "quantity": 1}],
            promo_code=promo.code,
        )

        result = self.service.create_order(request)

        self.assertEqual(result.total, Decimal("200.00"))
        self.assertEqual(PromoRedemption.objects.count(), 1)

    def test_create_order_should_raise_404_when_user_not_found(self) -> None:
        request = self._request(user_id=ShopUser.objects.last().pk + 999)

        with self.assertRaises(OrderServiceError) as exc:
            self.service.create_order(request)

        self.assertEqual(exc.exception.status, 404)
        self.assertEqual(exc.exception.message, "Пользователь не найден")

    def test_create_order_should_raise_when_good_not_found(self) -> None:
        request = self._request(goods=[{"good_id": 999999, "quantity": 1}])

        with self.assertRaises(OrderServiceError) as exc:
            self.service.create_order(request)

        self.assertEqual(exc.exception.status, 400)
        self.assertEqual(exc.exception.message, "Не все товары найдены")

    def test_create_order_should_raise_when_promo_not_found(self) -> None:
        request = self._request(promo_code="NOPE")

        with self.assertRaises(OrderServiceError) as exc:
            self.service.create_order(request)

        self.assertEqual(exc.exception.status, 400)
        self.assertEqual(exc.exception.message, "Промокод не найден")

    def test_create_order_should_raise_when_promo_expired(self) -> None:
        promo = self.create_promo(code="OLD")
        promo.valid_until = timezone.now() - timedelta(minutes=1)
        promo.save(update_fields=["valid_until"])
        request = self._request(promo_code=promo.code)

        with self.assertRaises(OrderServiceError) as exc:
            self.service.create_order(request)

        self.assertEqual(exc.exception.status, 400)
        self.assertEqual(exc.exception.message, "Промокод просрочен")

    def test_create_order_should_raise_when_promo_limit_is_exhausted(self) -> None:
        promo = self.create_promo(code="LIMIT", max_uses=1, uses_count=1)
        request = self._request(promo_code=promo.code)

        with self.assertRaises(OrderServiceError) as exc:
            self.service.create_order(request)

        self.assertEqual(exc.exception.status, 400)
        self.assertEqual(
            exc.exception.message, "Лимит использований промокода исчерпан"
        )

    def test_create_order_should_rollback_transaction_when_user_redeems_promo_twice(
        self,
    ) -> None:
        promo = self.create_promo(max_uses=10)
        PromoRedemption.objects.create(user=self.user, promo=promo)
        request = self._request(promo_code=promo.code)

        with self.assertRaises(OrderServiceError) as exc:
            self.service.create_order(request)

        promo.refresh_from_db()
        self.assertEqual(exc.exception.status, 400)
        self.assertEqual(
            exc.exception.message, "Промокод уже использован этим пользователем"
        )
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.assertEqual(promo.uses_count, 0)
