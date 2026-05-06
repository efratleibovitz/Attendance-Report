from abc import ABC, abstractmethod
from Entities.attendance import AttendanceRow


class TransformationObserver(ABC):
    """ממשק לכל observer שרוצה לקבל התראות על טרנספורמציות."""

    @abstractmethod
    def on_row_transformed(self, original: AttendanceRow, result: AttendanceRow) -> None:
        """נקרא אחרי כל שורה שעברה טרנספורמציה בהצלחה."""
        ...

    @abstractmethod
    def on_row_fallback(self, original: AttendanceRow, error: Exception) -> None:
        """נקרא כשטרנספורמציה נכשלת ונופלים בחזרה לשורה המקורית."""
        ...


class AuditObserver(TransformationObserver):
    """Observer שכותב audit statistics לקובץ לוג."""

    def __init__(self, audit_path: str):
        self._audit_path = audit_path
        self._success = 0
        self._fallback = 0

    def on_row_transformed(self, original: AttendanceRow, result: AttendanceRow) -> None:
        self._success += 1
        self._write(f"OK | {result.date} | {result.start_time} → {result.end_time} | total={result.total_hours}")

    def on_row_fallback(self, original: AttendanceRow, error: Exception) -> None:
        self._fallback += 1
        self._write(f"FALLBACK | {original.date} | {error}")

    def summary(self) -> str:
        return f"transformed={self._success}, fallback={self._fallback}"

    def _write(self, message: str) -> None:
        from datetime import datetime
        line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {message}\n"
        with open(self._audit_path, "a", encoding="utf-8") as f:
            f.write(line)
