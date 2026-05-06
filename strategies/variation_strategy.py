import random
from datetime import datetime, timedelta
from Entities.attendance import AttendanceRow, MonthlySummary

STANDARD_DAY_HOURS = 8.0
BREAK_MINUTES = 30


class VariationStrategy:
    def apply_variation(self, rows: list, summary):
        new_rows = []
        total_minutes = 0
        fmt = "%H:%M"

        for row in rows:
            start_str = row.start_time if hasattr(row, 'start_time') else row['start_time']
            end_str   = row.end_time   if hasattr(row, 'end_time')   else row['end_time']
            date_val  = row.date       if hasattr(row, 'date')       else row['date']
            day_val   = (row.day_of_week if hasattr(row, 'day_of_week') else row.get('day_of_week', '')) or ''

            try:
                start_dt = datetime.strptime(start_str.strip(), fmt)
                end_dt   = datetime.strptime(end_str.strip(),   fmt)
            except ValueError:
                continue

            offset    = random.randint(-5, 5)
            new_start = start_dt + timedelta(minutes=offset)
            new_end   = end_dt   + timedelta(minutes=offset)

            worked_seconds = (new_end - new_start).total_seconds()
            if worked_seconds < 0:
                worked_seconds += 24 * 3600
            worked_min = worked_seconds / 60 - BREAK_MINUTES
            if worked_min < 0:
                worked_min = 0
            total_h = round(worked_min / 60, 2)
            total_minutes += worked_min

            standard_min = STANDARD_DAY_HOURS * 60
            if worked_min > standard_min:
                h100 = round(standard_min / 60, 2)
                h125 = round((worked_min - standard_min) / 60, 2)
            else:
                h100, h125 = total_h, None

            new_rows.append(AttendanceRow(
                date=date_val,
                day_of_week=day_val,
                start_time=new_start.strftime(fmt),
                end_time=new_end.strftime(fmt),
                total_hours=total_h,
                break_minutes=BREAK_MINUTES,
                h100=h100,
                h125=h125,
            ))

        total_payment = getattr(summary, 'total_payment', None) or (summary.get('total_payment', 0) if isinstance(summary, dict) else 0)
        new_summary = MonthlySummary(
            total_days=len(new_rows),
            total_hours=round(total_minutes / 60, 2),
            total_payment=total_payment
        )
        return new_rows, new_summary
