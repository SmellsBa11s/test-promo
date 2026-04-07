import json
from decimal import Decimal

from django.test import Client

from src.orders.tests.base import OrdersBaseTestCase


class CreateOrderViewTests(OrdersBaseTestCase):
    endpoint = "/api/orders/"

    def setUp(self) -> None:
        super().setUp()
        self.client = Client()

    def test_should_return_415_when_content_type_is_not_json(self) -> None:
        response = self.client.post(self.endpoint, data={"x": "plain"})

        self.assertEqual(response.status_code, 415)
        self.assertEqual(
            response.json()["error"], "Ожидается Content-Type: application/json"
        )

    def test_should_return_400_when_json_is_invalid(self) -> None:
        response = self.client.post(
            self.endpoint,
            data="{invalid}",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Некорректный JSON")

    def test_should_return_422_when_payload_validation_fails(self) -> None:
        payload = {"user_id": self.user.pk, "goods": []}

        response = self.client.post(
            self.endpoint,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn("error", response.json())

    def test_should_return_service_error_status_and_message(self) -> None:
        payload = {
            "user_id": 999999,
            "goods": [{"good_id": self.apple.pk, "quantity": 1}],
        }

        response = self.client.post(
            self.endpoint,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"], "Пользователь не найден")

    def test_should_create_order_and_return_201(self) -> None:
        payload = {
            "user_id": self.user.pk,
            "goods": [{"good_id": self.apple.pk, "quantity": 2}],
        }

        response = self.client.post(
            self.endpoint,
            data=json.dumps(payload),
            content_type="application/json",
        )
        data = response.json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(data["user_id"], self.user.pk)
        self.assertEqual(data["price"], 200)
        self.assertEqual(data["total"], 200)
        self.assertEqual(data["discount"], "0")
        self.assertEqual(len(data["goods"]), 1)
        self.assertEqual(data["goods"][0]["good_id"], self.apple.pk)
        self.assertEqual(Decimal(str(data["goods"][0]["total"])), Decimal("200"))
