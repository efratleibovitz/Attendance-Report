import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from parsers.parser_a import ParserA
from parsers.parser_b import ParserB


SAMPLE_TEXT_A = """
02/02/2023 ראשון גונן 08:00 16:00 00:30 7.50 7.50 0.00 0.00 0.00
07/02/2023 שלישי גונן 08:00 16:00 00:30 7.50 7.50 0.00 0.00 0.00
20 ימים
סה"כ שעות 110.50
"""

SAMPLE_TEXT_B = """
| 1/9/22 | ראשון | 8:30 | 12:00 | 3.50 |
| 2/9/22 | שני   | 8:30 | 12:00 | 3.50 |
סה"כ שעות חודשיות 63.02
"""


class TestParserA:
    def setup_method(self):
        self.parser = ParserA()

    def test_parse_rows_returns_correct_count(self):
        rows, _ = self.parser.parse(SAMPLE_TEXT_A)
        assert len(rows) == 2

    def test_parse_rows_correct_date(self):
        rows, _ = self.parser.parse(SAMPLE_TEXT_A)
        assert rows[0].date == "02/02/2023"

    def test_parse_rows_correct_times(self):
        rows, _ = self.parser.parse(SAMPLE_TEXT_A)
        import datetime
        assert rows[0].start_time == datetime.time(8, 0)
        assert rows[0].end_time == datetime.time(16, 0)

    def test_parse_summary_total_days(self):
        _, summary = self.parser.parse(SAMPLE_TEXT_A)
        assert summary.total_days == 20

    def test_parse_summary_total_hours(self):
        _, summary = self.parser.parse(SAMPLE_TEXT_A)
        assert summary.total_hours == 110.50

    def test_empty_text_returns_empty_rows(self):
        rows, _ = self.parser.parse("")
        assert rows == []


class TestParserB:
    def setup_method(self):
        self.parser = ParserB()

    def test_parse_rows_returns_correct_count(self):
        rows, _ = self.parser.parse(SAMPLE_TEXT_B)
        assert len(rows) == 2

    def test_parse_rows_correct_date(self):
        rows, _ = self.parser.parse(SAMPLE_TEXT_B)
        assert rows[0].date == "1/9/22"

    def test_parse_rows_correct_times(self):
        rows, _ = self.parser.parse(SAMPLE_TEXT_B)
        import datetime
        assert rows[0].start_time == datetime.time(8, 30)
        assert rows[0].end_time == datetime.time(12, 0)

    def test_parse_summary_total_hours(self):
        _, summary = self.parser.parse(SAMPLE_TEXT_B)
        assert summary.total_hours == 63.02

    def test_empty_text_returns_empty_rows(self):
        rows, _ = self.parser.parse("")
        assert rows == []
