from typing import List, Optional
from Entities.attendance import AttendanceRow, MonthlySummary
from Entities.exceptions import TransformationError
from strategies.observers import TransformationObserver


class TransformationService:
    """
    מנהל את הטרנספורמציה של דוח שלם.
    מאותת ל-observers אחרי כל שורה - בלי לשנות את לוגיקת ה-transform.
    """

    def __init__(
        self,
        strategy_registry: dict,
        observers: Optional[List[TransformationObserver]] = None,
    ):
        self._registry = strategy_registry
        self._observers: List[TransformationObserver] = observers or []

    def transform_report(self, report_type: str, rows: list, summary: MonthlySummary):
        strategy = self._registry.get(report_type)
        if strategy is None:
            raise TransformationError(f"No strategy for report type: {report_type}")

        new_rows, new_summary = strategy.process(rows, summary)

        # אותת ל-observers על כל שורה
        for original, transformed in zip(rows, new_rows):
            if original is transformed:
                for obs in self._observers:
                    obs.on_row_fallback(original, TransformationError("validation failed"))
            else:
                for obs in self._observers:
                    obs.on_row_transformed(original, transformed)

        return new_rows, new_summary
