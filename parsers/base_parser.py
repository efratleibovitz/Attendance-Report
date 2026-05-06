import re
from abc import ABC, abstractmethod
from Entities.attendance import AttendanceRow, MonthlySummary


class BaseParser(ABC):

    def parse(self, text: str):
        """Template Method - מגדיר את הרצף הקבוע של השלבים."""
        clean = self.clean_text(text)
        rows = self._parse_rows(clean)
        summary = self._parse_summary(clean, rows)
        return rows, summary

    def clean_text(self, text: str) -> str:
        return re.sub(r'[\[\]{}]', ' ', text)

    @abstractmethod
    def _parse_rows(self, text: str) -> list:
        """חילוץ שורות הנוכחות מהטקסט."""
        ...

    @abstractmethod
    def _parse_summary(self, text: str, rows: list) -> MonthlySummary:
        """חילוץ סיכום חודשי מהטקסט."""
        ...