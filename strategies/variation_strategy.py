import random
import datetime
from Entities.attendance import AttendanceRow, MonthlySummary
from Entities.rules import TYPE_A_RULES, PARSER_RULES


def _to_minutes(t: datetime.time) -> int:
    return t.hour * 60 + t.minute


def _from_minutes(total: int) -> datetime.time:
    total = total % (24 * 60)
    return datetime.time(total // 60, total % 60)


def _row_seed(date_str: str) -> int:
    """מחשב seed דטרמיניסטי מהתאריך של השורה."""
    for sep in ('/', '.'):
        parts = date_str.split(sep)
        if len(parts) == 3:
            d, m, y = parts
            if len(y) == 2:
                y = '20' + y
            try:
                return int(y) * 10000 + int(m) * 100 + int(d)
            except ValueError:
                pass
    return hash(date_str) % 100000


class VariationStrategy:
    def apply_variation(self, rows: list, summary):
        new_rows = []
        total_minutes = 0
        rules = TYPE_A_RULES

        for row in rows:
            try:
                if isinstance(row.start_time, str):
                    from datetime import datetime as dt
                    start_t = dt.strptime(row.start_time.strip(), "%H:%M").time()
                    end_t   = dt.strptime(row.end_time.strip(),   "%H:%M").time()
                else:
                    start_t = row.start_time
                    end_t   = row.end_time
            except ValueError:
                continue

            offset    = random.Random(_row_seed(row.date)).randint(0, rules.jitter_minutes - 1) + 1
            new_start = _from_minutes(_to_minutes(start_t) + offset)
            new_end   = _from_minutes(_to_minutes(end_t)   + offset)

            worked_min = _to_minutes(new_end) - _to_minutes(new_start) - rules.break_minutes
            if worked_min < 0:
                worked_min += 24 * 60
            total_h = round(worked_min / 60, 2)
            total_minutes += worked_min

            if worked_min > rules.standard_day_hours * 60:
                h100 = round(rules.standard_day_hours, 2)
                h125 = round((worked_min - rules.standard_day_hours * 60) / 60, 2)
            else:
                h100, h125 = total_h, None

            new_rows.append(AttendanceRow(
                date=row.date,
                day_of_week=row.day_of_week if hasattr(row, 'day_of_week') else '',
                start_time=new_start,
                end_time=new_end,
                total_hours=total_h,
                break_minutes=rules.break_minutes,
                h100=h100,
                h125=h125,
            ))

        total_payment = getattr(summary, 'total_payment', None) or 0
        new_summary = MonthlySummary(
            total_days=len(new_rows),
            total_hours=round(total_minutes / 60, 2),
            total_payment=total_payment
        )
        return new_rows, new_summary
