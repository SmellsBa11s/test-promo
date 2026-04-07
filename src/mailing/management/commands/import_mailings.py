from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from src.service.exceptions import MailingServiceError
from src.service.service import service


class Command(BaseCommand):
    help = "Import mailings from an XLSX file and dispatch emails (simulated)."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "file_path",
            type=str,
            help="Path to the XLSX file with mailings",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        file_path = Path(options["file_path"])
        if not file_path.exists():
            raise CommandError(f"File not found: {file_path}")
        if file_path.suffix.lower() != ".xlsx":
            raise CommandError("Only .xlsx files are supported")

        try:
            result = service.mailing_service.import_from_xlsx(file_path=file_path)
        except MailingServiceError as exc:
            raise CommandError(exc.message) from exc

        self.stdout.write("Import finished")
        self.stdout.write(f"Rows processed: {result.processed}")
        self.stdout.write(f"Records created: {result.created}")
        self.stdout.write(f"Records skipped: {result.skipped}")
        self.stdout.write(f"Rows with errors: {result.errors}")
