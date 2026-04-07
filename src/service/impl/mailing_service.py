from pathlib import Path
from random import randint
from time import sleep
from typing import Any

from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook
from pydantic import ValidationError

from src.logger import get_logger
from src.mailing.models import MailingRecord
from src.mailing.schemas import MailingImportResultOut, MailingImportRowIn
from src.service.exceptions import MailingServiceError

logger = get_logger().bind(module="mailing_service")

REQUIRED_HEADERS = ("external_id", "user_id", "email", "subject", "message")


def send_email(*, email: str, subject: str, message: str) -> None:
    delay = randint(5, 20)
    sleep(delay)
    logger.info(
        "email_dispatch_simulated",
        recipient_email=email,
        delay_seconds=delay,
        subject_char_len=len(subject),
        message_char_len=len(message),
    )


class MailingService:
    def import_from_xlsx(self, *, file_path: str | Path) -> MailingImportResultOut:
        workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
        result = MailingImportResultOut()
        imported_external_ids: set[str] = set()

        try:
            sheet = workbook.active
            rows = sheet.iter_rows(values_only=True)
            header_row = next(rows, None)
            if header_row is None:
                raise MailingServiceError(
                    "Workbook has no header row",
                    code="empty_workbook_header",
                )

            header_map = self._build_header_map(header_row)

            for row_number, row in enumerate(rows, start=2):
                if self._is_empty_row(row):
                    continue

                result.processed += 1

                try:
                    parsed_row = self._parse_row(row=row, header_map=header_map)

                    if parsed_row.external_id in imported_external_ids:
                        result.skipped += 1
                        continue

                    if MailingRecord.objects.filter(
                        external_id=parsed_row.external_id
                    ).exists():
                        imported_external_ids.add(parsed_row.external_id)
                        result.skipped += 1
                        continue

                    with transaction.atomic():
                        record = MailingRecord.objects.create(
                            external_id=parsed_row.external_id,
                            user_id=parsed_row.user_id,
                            email=parsed_row.email,
                            subject=parsed_row.subject,
                            message=parsed_row.message,
                        )
                        send_email(
                            email=parsed_row.email,
                            subject=parsed_row.subject,
                            message=parsed_row.message,
                        )
                        record.sent_at = timezone.now()
                        record.save(update_fields=["sent_at"])

                    imported_external_ids.add(parsed_row.external_id)
                    result.created += 1
                except ValidationError as exc:
                    logger.warning(
                        "mailing_row_import_failed",
                        row_number=row_number,
                        reason="validation_error",
                        issues=[
                            {
                                "path": [str(part) for part in err.get("loc", ())],
                                "type": err["type"],
                            }
                            for err in exc.errors()
                        ],
                    )
                    result.errors += 1
                except MailingServiceError as exc:
                    logger.warning(
                        "mailing_row_import_failed",
                        row_number=row_number,
                        reason=exc.code,
                    )
                    result.errors += 1

            return result
        finally:
            workbook.close()

    def _build_header_map(self, header_row: tuple[Any, ...]) -> dict[str, int]:
        headers = [
            str(value).strip() if value is not None else "" for value in header_row
        ]
        mapping = {name: index for index, name in enumerate(headers) if name}

        missing_headers = [
            header for header in REQUIRED_HEADERS if header not in mapping
        ]
        if missing_headers:
            raise MailingServiceError(
                "Missing required columns: " + ", ".join(missing_headers),
                code="missing_required_columns",
            )
        return mapping

    def _parse_row(
        self,
        *,
        row: tuple[Any, ...],
        header_map: dict[str, int],
    ) -> MailingImportRowIn:
        return MailingImportRowIn(
            external_id=self._cell_to_text(
                "external_id", row=row, header_map=header_map
            ),
            user_id=self._cell_to_int("user_id", row=row, header_map=header_map),
            email=self._cell_to_text("email", row=row, header_map=header_map),
            subject=self._cell_to_text("subject", row=row, header_map=header_map),
            message=self._cell_to_text("message", row=row, header_map=header_map),
        )

    def _cell_value(
        self,
        name: str,
        *,
        row: tuple[Any, ...],
        header_map: dict[str, int],
    ) -> Any:
        index = header_map[name]
        if index >= len(row):
            return None
        return row[index]

    def _cell_to_text(
        self,
        name: str,
        *,
        row: tuple[Any, ...],
        header_map: dict[str, int],
    ) -> str:
        value = self._cell_value(name, row=row, header_map=header_map)
        if value is None:
            return ""
        return str(value).strip()

    def _cell_to_int(
        self,
        name: str,
        *,
        row: tuple[Any, ...],
        header_map: dict[str, int],
    ) -> int | str:
        value = self._cell_value(name, row=row, header_map=header_map)
        if value is None:
            return ""
        try:
            return int(value)
        except (ValueError, TypeError):
            return str(value)

    def _is_empty_row(self, row: tuple[Any, ...]) -> bool:
        return all(value is None or str(value).strip() == "" for value in row)
