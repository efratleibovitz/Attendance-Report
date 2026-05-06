from abc import ABC, abstractmethod
from datetime import datetime
from Entities.attendance import AttendanceRow, MonthlySummary

BREAK_MINUTES = 30
STANDARD_DAY_HOURS = 8.0


def _compute_total(start_str: str, end_str: str) -> float:
    s = datetime.strptime(start_str.strip(), "%H:%M")
    e = datetime.strptime(end_str.strip(),   "%H:%M")
    worked_min = (e.hour * 60 + e.minute) - (s.hour * 60 + s.minute) - BREAK_MINUTES
    if worked_min < 0:
        worked_min += 24 * 60
    return round(worked_min / 60, 2)


class BaseReportStrategy(ABC):
    @abstractmethod
    def process(self, rows: list, summary: MonthlySummary):
        """מקבל רשימת AttendanceRow ו-MonthlySummary, מחזיר (new_rows, new_summary)."""
        ...


class TypeAStrategy(BaseReportStrategy):
    """Type A (הנשר): מחשב total → h100 בלבד, ללא h125."""

    def process(self, rows: list, summary: MonthlySummary):
        new_rows = []
        for row in rows:
            try:
                total = _compute_total(row.start_time, row.end_time)
            except ValueError:
                continue
            new_rows.append(AttendanceRow(
                date=row.date,
                day_of_week=row.day_of_week,
                start_time=row.start_time,
                end_time=row.end_time,
                total_hours=total,
                location=row.location,
                break_minutes=BREAK_MINUTES,
                h100=total,
                h125=None,
                h150=None,
                shabbat=None,
            ))

        new_summary = MonthlySummary(
            total_days=len(new_rows),
            total_hours=round(sum(r.total_hours for r in new_rows), 2),
            total_payment=summary.total_payment,
        )
        return new_rows, new_summary


class TypeBStrategy(BaseReportStrategy):
    """Type B: מחשב total, מעל 8 שעות → h125."""

    def process(self, rows: list, summary: MonthlySummary):
        new_rows = []
        for row in rows:
            try:
                total = _compute_total(row.start_time, row.end_time)
            except ValueError:
                continue

            standard = STANDARD_DAY_HOURS
            if total > standard:
                h100 = round(standard, 2)
                h125 = round(total - standard, 2)
            else:
                h100, h125 = total, None

            new_rows.append(AttendanceRow(
                date=row.date,
                day_of_week=row.day_of_week,
                start_time=row.start_time,
                end_time=row.end_time,
                total_hours=total,
                location=row.location,
                break_minutes=BREAK_MINUTES,
                h100=h100,
                h125=h125,
                h150=None,
                shabbat=None,
            ))

        new_summary = MonthlySummary(
            total_days=len(new_rows),
            total_hours=round(sum(r.total_hours for r in new_rows), 2),
            total_payment=summary.total_payment,
        )
        return new_rows, new_summary


from strategies.validating_decorator import ValidatingStrategyDecorator

STRATEGY_REGISTRY = {
    "Type_A": ValidatingStrategyDecorator(TypeAStrategy()),
    "Type_B": ValidatingStrategyDecorator(TypeBStrategy()),
}
