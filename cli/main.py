import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.transformService import TransformService
from strategies.variation_strategy import VariationStrategy
from strategies.report_strategies import STRATEGY_REGISTRY
from renderers.html_renderer import HTMLRenderer


def run(pdf_path: str, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]

    # שלב 1: OCR + חילוץ נתונים
    service = TransformService()
    result = service.process_file(pdf_path)

    # שלב 2: שמירת xlsx
    xlsx_path = os.path.join(output_dir, f"{base_name}.xlsx")
    service.save_to_xlsx(result, xlsx_path)
    print(f"✅ xlsx: {xlsx_path}")

    # שלב 3: variation
    from Entities.attendance import AttendanceRow, MonthlySummary
    import re, datetime

    DAYS = ['שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת', 'ראשון']

    def _get_day(date_str):
        for sep in ('/', '.'):
            parts = date_str.split(sep)
            if len(parts) == 3:
                d, m, y = parts
                if len(y) == 2:
                    y = '20' + y
                try:
                    return DAYS[datetime.date(int(y), int(m), int(d)).weekday()]
                except ValueError:
                    pass
        return ''

    rows = [
        AttendanceRow(
            date=r.date,
            day_of_week=_get_day(r.date),
            start_time=r.start_time,
            end_time=r.end_time,
            total_hours=float(r.total) if r.total else 0.0
        )
        for r in result['data'] if r.start_time and r.end_time
    ]

    summary_data = result['summary']
    from Entities.attendance import MonthlySummary
    summary = MonthlySummary(
        total_days=int(summary_data.get('total_days', len(rows))),
        total_hours=float(summary_data.get('total_hours', sum(r.total_hours for r in rows)))
    )

    variator = VariationStrategy()
    new_rows, new_summary = variator.apply_variation(rows, summary)

    # שלב 4: strategy (TypeA/TypeB + validation)
    report_type = result['type']
    strategy = STRATEGY_REGISTRY.get(report_type)
    if strategy:
        new_rows, new_summary = strategy.process(new_rows, new_summary)

    # שלב 5: HTML
    html_path = os.path.join(output_dir, f"{base_name}.html")
    HTMLRenderer().render(new_rows, new_summary, html_path, report_type)
    print(f"✅ html: {html_path}")


def main():
    parser = argparse.ArgumentParser(description="Attendance Report Generator")
    parser.add_argument("pdf", help="נתיב לקובץ PDF")
    parser.add_argument("-o", "--output", default="/data", help="תיקיית פלט")
    args = parser.parse_args()

    if not os.path.exists(args.pdf):
        print(f"❌ קובץ לא נמצא: {args.pdf}")
        sys.exit(1)

    run(args.pdf, args.output)


if __name__ == "__main__":
    main()
