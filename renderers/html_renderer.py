from jinja2 import Template
import os

TEMPLATE_A = """
<!DOCTYPE html>
<html dir="rtl" lang="he">
<head>
    <meta charset="UTF-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 15px; background-color: #f9f9f9; }
        .header { text-align: center; font-weight: bold; font-size: 22px; margin-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th { background-color: #e0e0e0; border: 1px solid #000; padding: 6px; font-size: 12px; }
        td { border: 1px solid #000; padding: 5px; text-align: center; font-size: 11px; }
        .summary { margin-top: 15px; border: 1px solid #000; width: 250px; padding: 10px; background: #fff; }
    </style>
</head>
<body>
    <div class="header">נ.ע. הנשר כח אדם בע"מ - דו"ח נוכחות</div>
    <table>
        <thead>
            <tr>
                <th>תאריך</th>
                <th>יום</th>
                <th>מקום</th>
                <th>כניסה</th>
                <th>יציאה</th>
                <th>הפסקה</th>
                <th>סה"כ</th>
                <th>100%</th>
                <th>125%</th>
                <th>150%</th>
                <th>שבת</th>
            </tr>
        </thead>
        <tbody>
            {% for row in rows %}
            <tr>
                <td>{{ row.date }}</td>
                <td>{{ row.day_of_week }}</td>
                <td>{{ row.location or '' }}</td>
                <td>{{ row.start_time }}</td>
                <td>{{ row.end_time }}</td>
                <td>{{ '%02d:%02d' % (row.break_minutes // 60, row.break_minutes % 60) }}</td>
                <td>{{ '%.2f' % row.total_hours }}</td>
                <td>{{ '%.2f' % row.h100 if row.h100 is not none else '' }}</td>
                <td>{{ '%.2f' % row.h125 if row.h125 is not none else '' }}</td>
                <td>{{ '%.2f' % row.h150 if row.h150 is not none else '' }}</td>
                <td>{{ '%.2f' % row.shabbat if row.shabbat is not none else '0.00' }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    <div class="summary">
        <div>סה"כ שעות: {{ summary.total_hours }}</div>
        <div>שעות 100%: {{ summary.total_hours }}</div>
        <div>שעות 125%: 0.00</div>
        <div>סה"כ ימים: {{ summary.total_days }}</div>
    </div>
</body>
</html>
"""

TEMPLATE_B = """
<!DOCTYPE html>
<html dir="rtl" lang="he">
<head>
    <meta charset="UTF-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; color: #333; }
        .title { text-align: center; font-size: 26px; font-weight: bold; margin-bottom: 5px; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th { background-color: #f8f9fa; border: 1px solid #000; padding: 10px; font-size: 14px; }
        td { border: 1px solid #000; padding: 8px; text-align: center; font-size: 13px; }
        .summary { margin-top: 40px; border-top: 2px solid #000; padding-top: 15px; }
        .summary-title { font-size: 20px; font-weight: bold; text-decoration: underline; margin-bottom: 10px; }
        .summary-item { margin-bottom: 5px; font-size: 15px; }
    </style>
</head>
<body>
    <div class="title">Attendance Report - Type B</div>
    <table>
        <thead>
            <tr>
                <th>Date</th>
                <th>Day</th>
                <th>Location</th>
                <th>Entry</th>
                <th>Exit</th>
                <th>Break</th>
                <th>Total</th>
                <th>100%</th>
                <th>125%</th>
                <th>150%</th>
            </tr>
        </thead>
        <tbody>
            {% for row in rows %}
            <tr>
                <td>{{ row.date }}</td>
                <td>{{ row.day_of_week }}</td>
                <td>{{ row.location or '' }}</td>
                <td>{{ row.start_time }}</td>
                <td>{{ row.end_time }}</td>
                <td>{{ '%02d:%02d' % (row.break_minutes // 60, row.break_minutes % 60) }}</td>
                <td>{{ '%.2f' % row.total_hours }}</td>
                <td>{{ '%.2f' % row.h100 if row.h100 is not none else '' }}</td>
                <td>{{ '%.2f' % row.h125 if row.h125 is not none else '' }}</td>
                <td>{{ '%.2f' % row.h150 if row.h150 is not none else '' }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    <div class="summary">
        <div class="summary-title">Summary:</div>
        <div class="summary-item">Total Days: {{ summary.total_days }}</div>
        <div class="summary-item">Total Hours: {{ summary.total_hours }}</div>
        <div class="summary-item">100% Hours: {{ summary.total_hours }}</div>
    </div>
</body>
</html>
"""


class HTMLRenderer:
    def render(self, rows, summary, output_filename="output.html", report_type="Type_A"):
        template_str = TEMPLATE_A if report_type == "Type_A" else TEMPLATE_B
        # המרת datetime.time למחרוזת רק כאן - בנקודת הפלט
        display_rows = []
        for row in rows:
            import datetime
            fmt_time = lambda t: t.strftime('%H:%M') if isinstance(t, datetime.time) else str(t)
            display_rows.append({
                'date': row.date,
                'day_of_week': row.day_of_week,
                'location': row.location,
                'start_time': fmt_time(row.start_time),
                'end_time': fmt_time(row.end_time),
                'break_minutes': row.break_minutes,
                'total_hours': row.total_hours,
                'h100': row.h100,
                'h125': row.h125,
                'h150': row.h150,
                'shabbat': row.shabbat,
            })
        html_content = Template(template_str).render(rows=display_rows, summary=summary)
        with open(output_filename, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"✅ Report saved to {output_filename}")