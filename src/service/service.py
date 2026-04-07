from src.service.impl.order_service import OrderService


class ServiceImpl:
    """Точка входа к бизнес-логике (подсервисы создаются при первом обращении)."""

    def __init__(self) -> None:
        self._order_service: OrderService | None = None

    @property
    def order_service(self) -> OrderService:
        if self._order_service is None:
            self._order_service = OrderService()
        return self._order_service


service = ServiceImpl()
