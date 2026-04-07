from decimal import Decimal
from typing import TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator


def _decimal_to_json_number(d: Decimal) -> int | float:
    if d == d.to_integral_value():
        return int(d)
    return float(d)


class GoodIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    good_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class CreateOrderRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    user_id: int = Field(..., gt=0)
    goods: list[GoodIn] = Field(..., min_length=1)
    promo_code: str | None = None

    @field_validator("promo_code", mode="before")
    @classmethod
    def empty_promo(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str) and not v.strip():
            return None
        return v


class OrderGoodItemOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    good_id: int
    quantity: int
    price: Decimal
    discount: str
    total: Decimal

    @field_serializer("price", "total", when_used="json")
    def _money_json(self, v: Decimal) -> int | float:
        return _decimal_to_json_number(v)


class CreateOrderResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int
    order_id: int
    goods: list[OrderGoodItemOut]
    price: Decimal
    discount: str
    total: Decimal

    @field_serializer("price", "total", when_used="json")
    def _money_json(self, v: Decimal) -> int | float:
        return _decimal_to_json_number(v)


class OrderLine(TypedDict):
    good_id: int
    quantity: int
    unit_price: Decimal
    discount_rate: Decimal
    line_total: Decimal
