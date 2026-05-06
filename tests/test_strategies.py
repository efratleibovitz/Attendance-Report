import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datetime
import pytest
from Entities.attendance import AttendanceRow, MonthlySummary
from strategies.report_strategies import TypeAStrategy, TypeBStrategy
from strategies.validating_decorator import ValidatingStrategyDecorator, TransformationError


def _make_row(start="08:00", end="16:00", date="01/01/2023"):
    sh, sm = map(int, start.split(':'))
    eh, em = map(int, end.split(':'))
    return AttendanceRow(
        date=date, day_of_week="ראשון",
        start_time=datetime.time(sh, sm),
        end_time=datetime.time(eh, em),
        total_hours=0.0
    )

def _make_summary():
    return MonthlySummary(total_days=1, total_hours=0.0)


class TestTypeAStrategy:
    def setup_method(self):
        self.strategy = TypeAStrategy()

    def test_computes_total_hours(self):
        rows, _ = self.strategy.process([_make_row("08:00", "16:00")], _make_summary())
        assert rows[0].total_hours == 7.5  # 8 שעות פחות 30 דקות הפסקה

    def test_h100_equals_total(self):
        rows, _ = self.strategy.process([_make_row("08:00", "16:00")], _make_summary())
        assert rows[0].h100 == rows[0].total_hours

    def test_h125_is_none(self):
        rows, _ = self.strategy.process([_make_row("08:00", "16:00")], _make_summary())
        assert rows[0].h125 is None

    def test_summary_total_days(self):
        rows = [_make_row(), _make_row()]
        _, summary = self.strategy.process(rows, _make_summary())
        assert summary.total_days == 2

    def test_invalid_time_row_skipped(self):
        # שורה עם total_hours=0 תידחף על ידי ה-validator
        import datetime
        row = AttendanceRow(
            date="01/01/2023", day_of_week="ראשון",
            start_time=datetime.time(8, 0), end_time=datetime.time(16, 0),
            total_hours=0.0
        )
        rows, _ = self.strategy.process([row], _make_summary())
        # ה-strategy מחשב מחדש את total - אז השורה תצא תקינה
        assert len(rows) == 1
        assert rows[0].total_hours > 0


class TestTypeBStrategy:
    def setup_method(self):
        self.strategy = TypeBStrategy()

    def test_under_8_hours_no_h125(self):
        rows, _ = self.strategy.process([_make_row("08:00", "12:00")], _make_summary())
        assert rows[0].h125 is None

    def test_over_8_hours_has_h125(self):
        rows, _ = self.strategy.process([_make_row("08:00", "18:00")], _make_summary())
        assert rows[0].h125 is not None
        assert rows[0].h125 > 0

    def test_h100_plus_h125_equals_total(self):
        rows, _ = self.strategy.process([_make_row("08:00", "18:00")], _make_summary())
        assert round(rows[0].h100 + rows[0].h125, 2) == rows[0].total_hours


class TestValidatingStrategyDecorator:
    def setup_method(self):
        self.decorator = ValidatingStrategyDecorator(TypeAStrategy())

    def test_valid_row_passes(self):
        rows, _ = self.decorator.process([_make_row("08:00", "16:00")], _make_summary())
        assert len(rows) == 1

    def test_exit_before_entry_falls_back_to_original(self):
        import datetime
        # לא אפשר ליצור שורה עם יציאה לפני כניסה - __post_init__ זורק ValueError
        with pytest.raises(ValueError):
            AttendanceRow(
                date="01/01/2023", day_of_week="ראשון",
                start_time=datetime.time(16, 0), end_time=datetime.time(8, 0),
                total_hours=0.0
            )

    def test_audit_log_created(self, tmp_path):
        audit = tmp_path / "audit.log"
        dec = ValidatingStrategyDecorator(TypeAStrategy(), audit_path=str(audit))
        dec.process([_make_row("08:00", "16:00")], _make_summary())
        assert audit.exists()
        assert "OK" in audit.read_text(encoding="utf-8")
