import re
import datetime
from Entities.attendance import AttendanceRow, MonthlySummary
from .base_parser import BaseParser
from parsers.parser_a import _parse_time


class ParserB(BaseParser):

    def _parse_rows(self, text: str) -> list:
        row_pattern = r"(\d{1,2}/\d{1,2}/\d{2,4}).*?(\d{1,2}:\d{2}).*?(\d{1,2}:\d{2})"
        rows = []
        for m in re.findall(row_pattern, text):
            try:
                start_t = _parse_time(m[1])
                end_t   = _parse_time(m[2])
            except ValueError:
                continue
            rows.append(AttendanceRow(
                date=m[0],
                day_of_week="",
                start_time=start_t,
                end_time=end_t,
                total_hours=0.0
            ))
        return rows

    def _parse_summary(self, text: str, rows: list) -> MonthlySummary:
        payment_match = re.search(r'סה"כ לתשלום\s*₪?([\d,.]+)', text)
        hours_match   = re.search(r'סה"כ שעות חודשיות\s*([\d.]+)', text)
        payment = float(payment_match.group(1).replace(',', '')) if payment_match else 0.0
        total_h = float(hours_match.group(1)) if hours_match else 0.0
        return MonthlySummary(total_days=len(rows), total_hours=total_h, total_payment=payment)
