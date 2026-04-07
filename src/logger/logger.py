import structlog
import sys
from structlog.stdlib import BoundLogger


def configure_logger() -> None:
    log_level = "INFO"
    structlog.configure_once(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.CallsiteParameterAdder(
                [
                    structlog.processors.CallsiteParameter.FILENAME,
                    structlog.processors.CallsiteParameter.FUNC_NAME,
                    structlog.processors.CallsiteParameter.LINENO,
                ]
            ),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=False,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
    )


configure_logger()
logger: BoundLogger = structlog.get_logger()


def get_logger() -> BoundLogger:
    return logger
