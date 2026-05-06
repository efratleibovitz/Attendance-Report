import re
import datetime
from Entities.attendance import AttendanceRow, MonthlySummary
from Entities.exceptions import ParseError
from .base_parser import BaseParser


def _parse_time(raw: str) -> datetime.time:
    try:
        h, m = map(int, raw.replace('.', ':').split(':'))
        return datetime.time(h, m)
    except (ValueError, AttributeError):
        raise ParseError(f"שעה לא תקינה: {raw}")


class ParserA(BaseParser):

    def _parse_rows(self, text: str) -> list:
        rows = []
        for line in text.split('\n'):
            date_match = re.search(r"(\d{1,2}/\d{1,2}/\d{2,4})", line)
            times = re.findall(r"(\d{1,2}:\d{2})", line)
            if date_match and len(times) >= 2:
                try:
                    start_t = _parse_time(times[0])
                    end_t   = _parse_time(times[1])
                    total = round(((end_t.hour * 60 + end_t.minute) - (start_t.hour * 60 + start_t.minute)) / 60, 2)
                except ValueError:
                    continue
                rows.append(AttendanceRow(
                    date=date_match.group(1),
                    day_of_week='',
                    start_time=start_t,
                    end_time=end_t,
                    total_hours=total
                ))
        return rows

    def _parse_summary(self, text: str, rows: list) -> MonthlySummary:
        days_match  = re.search(r"(\d+)\s+ימים", text)
        total_days  = int(days_match.group(1)) if days_match else len(rows)
        all_totals  = re.findall(r"(?<![:\d])(\d+\.\d{2})(?![:\d])", text)
        total_hours = float(all_totals[-1]) if all_totals else 0.0
        return MonthlySummary(total_days=total_days, total_hours=total_hours)
