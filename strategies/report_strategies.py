from abc import ABC, abstractmethod
from datetime import datetime
from Entities.attendance import AttendanceRow, MonthlySummary
from Entities.rules import TYPE_A_RULES, TYPE_B_RULES


def _compute_total(start_t, end_t, break_minutes: int) -> float:
    worked_min = (end_t.hour * 60 + end_t.minute) - (start_t.hour * 60 + start_t.minute) - break_minutes
    if worked_min < 0:
        worked_min += 24 * 60
    return round(worked_min / 60, 2)


class BaseReportStrategy(ABC):
    @abstractmethod
    def process(self, rows: list, summary: MonthlySummary) -> tuple:
        """מקבל רשימת AttendanceRow ו-MonthlySummary, מחזיר (new_rows, new_summary)."""
        ...


class TypeAStrategy(BaseReportStrategy):
    """Type A (הנשר): מחשב total → h100 בלבד, ללא h125."""

    def process(self, rows: list, summary: MonthlySummary):
        rules = TYPE_A_RULES
        new_rows = []
        for row in rows:
            try:
                total = _compute_total(row.start_time, row.end_time, rules.break_minutes)
            except ValueError:
                continue
            new_rows.append(AttendanceRow(
                date=row.date,
                day_of_week=row.day_of_week,
                start_time=row.start_time,
                end_time=row.end_time,
                total_hours=total,
                location=row.location,
                break_minutes=rules.break_minutes,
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
        rules = TYPE_B_RULES
        new_rows = []
        for row in rows:
            try:
                total = _compute_total(row.start_time, row.end_time, rules.break_minutes)
            except ValueError:
                continue

            if total > rules.standard_day_hours:
                h100 = round(rules.standard_day_hours, 2)
                h125 = round(total - rules.standard_day_hours, 2)
            else:
                h100, h125 = total, None

            new_rows.append(AttendanceRow(
                date=row.date,
                day_of_week=row.day_of_week,
                start_time=row.start_time,
                end_time=row.end_time,
                total_hours=total,
                location=row.location,
                break_minutes=rules.break_minutes,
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


class TypeCStrategy(BaseReportStrategy):
    """Type C: מחשב total, מעל 10 שעות → h150."""

    def process(self, rows: list, summary: MonthlySummary):
        rules = TYPE_B_RULES
        new_rows = []
        for row in rows:
            try:
                total = _compute_total(row.start_time, row.end_time, rules.break_minutes)
            except ValueError:
                continue

            overtime_threshold = 10.0
            if total > overtime_threshold:
                h100 = round(overtime_threshold, 2)
                h150 = round(total - overtime_threshold, 2)
            else:
                h100, h150 = total, None

            new_rows.append(AttendanceRow(
                date=row.date,
                day_of_week=row.day_of_week,
                start_time=row.start_time,
                end_time=row.end_time,
                total_hours=total,
                location=row.location,
                break_minutes=rules.break_minutes,
                h100=h100,
                h125=None,
                h150=h150,
                shabbat=None,
            ))

        new_summary = MonthlySummary(
            total_days=len(new_rows),
            total_hours=round(sum(r.total_hours for r in new_rows), 2),
            total_payment=summary.total_payment,
        )
        return new_rows, new_summary


from strategies.validating_decorator import ValidatingStrategyDecorator
from strategies.rules_provider import RulesProvider

STRATEGY_REGISTRY = RulesProvider()
STRATEGY_REGISTRY.register("Type_A", ValidatingStrategyDecorator(TypeAStrategy()))
STRATEGY_REGISTRY.register("Type_B", ValidatingStrategyDecorator(TypeBStrategy()))
STRATEGY_REGISTRY.register("Type_C", ValidatingStrategyDecorator(TypeCStrategy()))
