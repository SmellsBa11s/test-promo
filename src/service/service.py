from src.service.impl.mailing_service import MailingService
from src.service.impl.order_service import OrderService


class ServiceImpl:
    """Точка входа к бизнес-логике (подсервисы создаются при первом обращении)."""

    def __init__(self) -> None:
        self._mailing_service: MailingService | None = None
        self._order_service: OrderService | None = None

    @property
    def mailing_service(self) -> MailingService:
        if self._mailing_service is None:
            self._mailing_service = MailingService()
        return self._mailing_service

    @property
    def order_service(self) -> OrderService:
        if self._order_service is None:
            self._order_service = OrderService()
        return self._order_service


service = ServiceImpl()
