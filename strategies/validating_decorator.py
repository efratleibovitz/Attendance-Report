import os
from datetime import datetime
from Entities.exceptions import TransformationError


class ValidatingStrategyDecorator:
    """עוטף BaseReportStrategy, מבצע validation ורושם audit.
    אם הוולידציה נכשלת - זורק TransformationError.
    ה-service תופס ונופל בחזרה לשורה המקורית.
    """

    def __init__(self, strategy, audit_path=None):
        self._strategy = strategy
        if audit_path is None:
            audit_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "outputs", "audit.log")
        self._audit_path = os.path.normpath(audit_path)

    def process(self, rows, summary):
        """מממש את אותו interface כמו BaseReportStrategy."""
        new_rows, new_summary = self._strategy.process(rows, summary)

        validated = []
        for original, transformed in zip(rows, new_rows):
            try:
                error = self._validate(transformed)
                if error:
                    raise TransformationError(error)
                self._log(transformed.date, None)
                validated.append(transformed)
            except TransformationError as e:
                self._log(original.date, str(e))
                validated.append(original)  # fallback לשורה המקורית

        return validated, new_summary

    @staticmethod
    def _validate(row):
        import datetime
        try:
            if isinstance(row.start_time, datetime.time):
                start, end = row.start_time, row.end_time
            else:
                from datetime import datetime as dt
                start = dt.strptime(row.start_time.strip(), "%H:%M").time()
                end   = dt.strptime(row.end_time.strip(),   "%H:%M").time()
        except ValueError:
            return "שעת כניסה/יציאה לא תקינה"
        if end <= start:
            return f"יציאה ({row.end_time}) לפני כניסה ({row.start_time})"
        if not (0 < row.total_hours <= 24):
            return f'סה"כ שעות לא הגיוני: {row.total_hours}'
        if row.break_minutes < 0:
            return f"הפסקה שלילית: {row.break_minutes}"
        return None

    def _log(self, date, error):
        status = f"FAIL | {error}" if error else "OK"
        line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {date} | {status}\n"
        with open(self._audit_path, "a", encoding="utf-8") as f:
            f.write(line)
