class OrderServiceError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        self.message = message
        self.status = status
        super().__init__(message)


class MailingServiceError(Exception):
    def __init__(self, message: str, *, code: str = "mailing_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)
