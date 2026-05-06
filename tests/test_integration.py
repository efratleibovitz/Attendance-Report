import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datetime
import pytest
from Entities.attendance import AttendanceRow, MonthlySummary
from strategies.variation_strategy import VariationStrategy
from strategies.report_strategies import STRATEGY_REGISTRY
from strategies.transformation_service import TransformationService
from strategies.observers import AuditObserver
from renderers.html_renderer import HTMLRenderer


def _make_rows(report_type="Type_A"):
    return [
        AttendanceRow(
            date="01/01/2023", day_of_week="ראשון",
            start_time=datetime.time(8, 0), end_time=datetime.time(16, 0), total_hours=0.0
        ),
        AttendanceRow(
            date="02/01/2023", day_of_week="שני",
            start_time=datetime.time(8, 30), end_time=datetime.time(17, 0), total_hours=0.0
        ),
    ]

def _make_summary():
    return MonthlySummary(total_days=2, total_hours=0.0)


class TestFullPipeline:

    def test_type_a_pipeline_produces_rows(self):
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        strategy = STRATEGY_REGISTRY.get("Type_A")
        final_rows, final_summary = strategy.process(new_rows, new_summary)
        assert len(final_rows) == 2
        assert final_rows[0].h100 is not None
        assert final_rows[0].h125 is None  # Type_A אין h125

    def test_type_b_pipeline_produces_rows(self):
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        strategy = STRATEGY_REGISTRY.get("Type_B")
        final_rows, final_summary = strategy.process(new_rows, new_summary)
        assert len(final_rows) == 2
        assert final_rows[0].h100 is not None

    def test_type_a_html_output_created(self, tmp_path):
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        strategy = STRATEGY_REGISTRY.get("Type_A")
        final_rows, final_summary = strategy.process(new_rows, new_summary)
        output = str(tmp_path / "output.html")
        HTMLRenderer().render(final_rows, final_summary, output, "Type_A")
        assert os.path.exists(output)
        content = open(output, encoding="utf-8").read()
        assert "01/01/2023" in content

    def test_type_b_html_output_created(self, tmp_path):
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        strategy = STRATEGY_REGISTRY.get("Type_B")
        final_rows, final_summary = strategy.process(new_rows, new_summary)
        output = str(tmp_path / "output.html")
        HTMLRenderer().render(final_rows, final_summary, output, "Type_B")
        assert os.path.exists(output)

    def test_summary_total_days_correct(self):
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        strategy = STRATEGY_REGISTRY.get("Type_A")
        _, final_summary = strategy.process(new_rows, new_summary)
        assert final_summary.total_days == 2

    def test_summary_total_hours_positive(self):
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        strategy = STRATEGY_REGISTRY.get("Type_A")
        _, final_summary = strategy.process(new_rows, new_summary)
        assert final_summary.total_hours > 0

    def test_observer_notified_after_each_row(self, tmp_path):
        audit_path = str(tmp_path / "audit.log")
        observer = AuditObserver(audit_path)
        service = TransformationService(
            strategy_registry=STRATEGY_REGISTRY,
            observers=[observer]
        )
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        service.transform_report("Type_A", new_rows, new_summary)
        # ה-observer קיבל התראה על כל שורה
        assert observer._success == len(new_rows)
        assert observer._fallback == 0

    def test_observer_logs_to_file(self, tmp_path):
        audit_path = str(tmp_path / "audit.log")
        observer = AuditObserver(audit_path)
        service = TransformationService(
            strategy_registry=STRATEGY_REGISTRY,
            observers=[observer]
        )
        rows = _make_rows()
        variator = VariationStrategy()
        new_rows, new_summary = variator.apply_variation(rows, _make_summary())
        service.transform_report("Type_A", new_rows, new_summary)
        log_content = open(audit_path, encoding="utf-8").read()
        assert "OK" in log_content
