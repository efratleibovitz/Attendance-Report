import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from Entities.attendance import AttendanceRow, MonthlySummary
from strategies.variation_strategy import VariationStrategy
from services.transformService import TransformService


def _make_row(start="08:00", end="16:00", date="01/01/2023"):
    return AttendanceRow(
        date=date, day_of_week="ראשון",
        start_time=start, end_time=end, total_hours=0.0
    )

def _make_summary():
    return MonthlySummary(total_days=1, total_hours=0.0)


class TestVariationStrategy:
    def setup_method(self):
        self.strategy = VariationStrategy()

    def test_returns_same_count(self):
        rows = [_make_row(), _make_row()]
        new_rows, _ = self.strategy.apply_variation(rows, _make_summary())
        assert len(new_rows) == len(rows)

    def test_times_changed_by_max_5_minutes(self):
        from datetime import datetime
        row = _make_row("08:00", "16:00")
        new_rows, _ = self.strategy.apply_variation([row], _make_summary())
        original_start = datetime.strptime("08:00", "%H:%M")
        new_start = datetime.strptime(new_rows[0].start_time, "%H:%M")
        diff = abs((new_start - original_start).total_seconds() / 60)
        assert diff <= 5

    def test_total_hours_computed(self):
        new_rows, _ = self.strategy.apply_variation([_make_row()], _make_summary())
        assert new_rows[0].total_hours > 0

    def test_invalid_time_row_skipped(self):
        row = _make_row("bad", "time")
        new_rows, _ = self.strategy.apply_variation([row], _make_summary())
        assert len(new_rows) == 0

    def test_summary_total_days_correct(self):
        rows = [_make_row(), _make_row()]
        _, summary = self.strategy.apply_variation(rows, _make_summary())
        assert summary.total_days == 2


class TestTransformService:
    def setup_method(self):
        self.service = TransformService()

    def test_identify_type_a(self):
        text = "נ.ע. הנשר כח אדם 125% 150% שבת"
        assert self.service.identify_report_type(text) == "Type_A"

    def test_identify_type_b(self):
        text = "| 1/9/22 | 8:30 | 12:00 |\n| 2/9/22 | 8:30 | 12:00 |"
        assert self.service.identify_report_type(text) == "Type_B"

    def test_extract_rows_type_b(self):
        text = "| 1/9/22 | ראשון | 8:30 | 12:00 | 3.50 |\n| 2/9/22 | שני | 8:30 | 12:00 | 3.50 |"
        rows = self.service.extract_rows(text, "Type_B")
        assert len(rows) == 2
        assert rows[0].date == "1/9/22"
        assert rows[0].start_time == "8:30"

    def test_extract_summary_type_a(self):
        text = "20 ימים\n110.50"
        summary = self.service.extract_summary(text, "Type_A")
        assert summary.get("total_days") == "20"

    def test_extract_summary_type_b(self):
        text = 'שעות 63.02 |'
        summary = self.service.extract_summary(text, "Type_B")
        assert summary.get("total_hours") == "63.02"
