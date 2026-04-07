from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase
from openpyxl import Workbook


class MailingBaseTestCase(TestCase):
    def setUp(self) -> None:
        super().setUp()
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.tmp_path = Path(self.temp_dir.name)

        self.user_id_1 = 1001
        self.user_id_2 = 1002

    def create_xlsx(
        self,
        *,
        headers: list[str],
        rows: list[list[object]],
        filename: str = "mailings.xlsx",
    ) -> Path:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(headers)
        for row in rows:
            sheet.append(row)

        file_path = self.tmp_path / filename
        workbook.save(file_path)
        workbook.close()
        return file_path
