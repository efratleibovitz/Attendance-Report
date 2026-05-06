import re
from datetime import datetime
from Entities.attendance import AttendanceRow, MonthlySummary
from .base_parser import BaseParser


class ParserA(BaseParser):

    def _parse_rows(self, text: str) -> list:
        rows = []
        for line in text.split('\n'):
            date_match = re.search(r"(\d{1,2}/\d{1,2}/\d{2,4})", line)
            times = re.findall(r"(\d{1,2}:\d{2})", line)
            if date_match and len(times) >= 2:
                start_t, end_t = times[0], times[1]
                try:
                    s = datetime.strptime(start_t, "%H:%M")
                    e = datetime.strptime(end_t,   "%H:%M")
                    total = round((e - s).total_seconds() / 3600, 2)
                except ValueError:
                    total = 0.0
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
