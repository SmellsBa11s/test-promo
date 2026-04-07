from django.test import SimpleTestCase
from pydantic import ValidationError

from src.orders.schemas import CreateOrderRequest


class CreateOrderRequestSchemaTests(SimpleTestCase):
    def test_should_convert_empty_promo_to_none(self) -> None:
        payload = {
            "user_id": 1,
            "goods": [{"good_id": 1, "quantity": 2}],
            "promo_code": "   ",
        }

        request = CreateOrderRequest.model_validate(payload)

        self.assertIsNone(request.promo_code)

    def test_should_reject_payload_with_unknown_fields(self) -> None:
        payload = {
            "user_id": 1,
            "goods": [{"good_id": 1, "quantity": 2, "extra": "x"}],
        }

        with self.assertRaises(ValidationError):
            CreateOrderRequest.model_validate(payload)

    def test_should_reject_empty_goods(self) -> None:
        payload = {"user_id": 1, "goods": []}

        with self.assertRaises(ValidationError):
            CreateOrderRequest.model_validate(payload)
