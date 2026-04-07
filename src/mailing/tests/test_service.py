from unittest.mock import patch

from src.mailing.models import MailingRecord
from src.mailing.tests.base import MailingBaseTestCase
from src.service.exceptions import MailingServiceError
from src.service.impl.mailing_service import MailingService


class MailingServiceTests(MailingBaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = MailingService()
        self.headers = ["external_id", "user_id", "email", "subject", "message"]

    @patch("src.service.impl.mailing_service.send_email")
    def test_import_should_create_records_and_skip_duplicates(
        self, send_email_mock
    ) -> None:
        MailingRecord.objects.create(
            external_id="ext-2",
            user_id=self.user_id_1,
            email="u1@example.com",
            subject="Old",
            message="Old",
        )
        file_path = self.create_xlsx(
            headers=self.headers,
            rows=[
                [
                    "ext-1",
                    self.user_id_1,
                    "u1@example.com",
                    "Hello",
                    "Message one",
                ],
                [
                    "ext-2",
                    self.user_id_1,
                    "u1@example.com",
                    "Hello",
                    "Message two",
                ],
                [
                    "ext-1",
                    self.user_id_2,
                    "u2@example.com",
                    "Hello",
                    "Message three",
                ],
            ],
        )

        result = self.service.import_from_xlsx(file_path=file_path)

        self.assertEqual(result.processed, 3)
        self.assertEqual(result.created, 1)
        self.assertEqual(result.skipped, 2)
        self.assertEqual(result.errors, 0)
        self.assertEqual(MailingRecord.objects.count(), 2)
        self.assertIsNotNone(MailingRecord.objects.get(external_id="ext-1").sent_at)
        send_email_mock.assert_called_once()

    @patch("src.service.impl.mailing_service.send_email")
    def test_import_should_count_errors_and_continue(self, send_email_mock) -> None:
        file_path = self.create_xlsx(
            headers=self.headers,
            rows=[
                ["ext-1", self.user_id_1, "wrong-email", "Bad", "Bad email"],
                ["ext-2", 999999, "u1@example.com", "Ok", "Second row ok"],
                ["ext-3", "abc", "u1@example.com", "Bad", "Bad user id"],
                ["ext-4", self.user_id_2, "u2@example.com", "Ok", "Fine"],
            ],
        )

        result = self.service.import_from_xlsx(file_path=file_path)

        self.assertEqual(result.processed, 4)
        self.assertEqual(result.created, 2)
        self.assertEqual(result.skipped, 0)
        self.assertEqual(result.errors, 2)
        self.assertEqual(MailingRecord.objects.count(), 2)
        self.assertEqual(send_email_mock.call_count, 2)

    def test_import_should_raise_when_required_headers_missing(self) -> None:
        file_path = self.create_xlsx(
            headers=["external_id", "user_id", "email", "subject"],
            rows=[["ext-1", self.user_id_1, "u1@example.com", "Hi"]],
            filename="bad_headers.xlsx",
        )

        with self.assertRaises(MailingServiceError):
            self.service.import_from_xlsx(file_path=file_path)
