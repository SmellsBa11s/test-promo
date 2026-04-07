from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError

from src.mailing.models import MailingRecord
from src.mailing.tests.base import MailingBaseTestCase


class ImportMailingsCommandTests(MailingBaseTestCase):
    @patch("src.service.impl.mailing_service.send_email")
    def test_command_should_print_import_stats(self, send_email_mock) -> None:
        file_path = self.create_xlsx(
            headers=["external_id", "user_id", "email", "subject", "message"],
            rows=[["ext-1", self.user_id_1, "u1@example.com", "Hi", "Hello"]],
        )

        output = StringIO()
        call_command("import_mailings", str(file_path), stdout=output)

        text = output.getvalue()
        self.assertIn("Import finished", text)
        self.assertIn("Rows processed: 1", text)
        self.assertIn("Records created: 1", text)
        self.assertIn("Records skipped: 0", text)
        self.assertIn("Rows with errors: 0", text)
        self.assertEqual(MailingRecord.objects.count(), 1)
        send_email_mock.assert_called_once()

    def test_command_should_fail_for_wrong_file_extension(self) -> None:
        wrong_path = self.tmp_path / "mailings.csv"
        wrong_path.write_text("x", encoding="utf-8")

        with self.assertRaises(CommandError):
            call_command("import_mailings", str(wrong_path))

    def test_command_should_fail_for_missing_file(self) -> None:
        missing_path = Path(self.tmp_path / "missing.xlsx")

        with self.assertRaises(CommandError):
            call_command("import_mailings", str(missing_path))
