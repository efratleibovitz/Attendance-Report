import os
import glob
import datetime
import openpyxl
from strategies.variation_strategy import VariationStrategy
from strategies.report_strategies import STRATEGY_REGISTRY
from strategies.transformation_service import TransformationService
from strategies.observers import AuditObserver
from renderers.html_renderer import HTMLRenderer
from Entities.attendance import AttendanceRow, MonthlySummary
from Entities.logger import get_logger

logger = get_logger(__name__)

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
OUTPUTS_DIR  = os.path.join(BASE_DIR, "data", "outputs")
SERVICES_DIR = OUTPUTS_DIR

DAYS = ['שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת', 'ראשון']


def _get_day_of_week(date_str: str) -> str:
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


def parse_xlsx_file(xlsx_path):
    rows = []
    report_type = "Type_A"
    summary_days, summary_hours = 0, 0.0

    wb = openpyxl.load_workbook(xlsx_path)
    ws = wb.active

    for row in ws.iter_rows(min_row=3, values_only=True):
        date, start, end, total, rtype = (str(v or '').strip() for v in row[:5])
        if rtype:
            report_type = rtype
        if not date or not start or not end:
            # שורת סיכום
            if date == 'סיכום':
                try:
                    summary_days  = int(start.replace('ימים: ', ''))
                    summary_hours = float(end.replace('שעות: ', ''))
                except ValueError:
                    pass
            continue
        try:
            total_f = float(total) if total else 0.0
        except ValueError:
            total_f = 0.0
        rows.append(AttendanceRow(
            date=date,
            day_of_week=_get_day_of_week(date),
            start_time=start,
            end_time=end,
            total_hours=total_f
        ))

    summary = MonthlySummary(
        total_days=summary_days or len(rows),
        total_hours=summary_hours or round(sum(r.total_hours for r in rows), 2)
    )
    return rows, summary, report_type


def process_xlsx_file(xlsx_path):
    rows, summary, report_type = parse_xlsx_file(xlsx_path)

    if not rows:
        print(f"No valid rows found in {xlsx_path}")
        return

    variator = VariationStrategy()
    new_rows, new_summary = variator.apply_variation(rows, summary)

    audit_path = os.path.join(OUTPUTS_DIR, "audit.log")
    service = TransformationService(
        strategy_registry=STRATEGY_REGISTRY,
        observers=[AuditObserver(audit_path)]
    )
    new_rows, new_summary = service.transform_report(report_type, new_rows, new_summary)

    renderer = HTMLRenderer()
    base_name = os.path.basename(xlsx_path).replace("extracted_data_", "").replace(".xlsx", "")
    output_name = os.path.join(OUTPUTS_DIR, f"{base_name}_converted.html")
    renderer.render(new_rows, new_summary, output_name, report_type)
    logger.info(f"Done: {output_name} ({len(new_rows)} rows, type={report_type})")


if __name__ == "__main__":
    xlsx_files = glob.glob(os.path.join(SERVICES_DIR, "extracted_data_*.xlsx"))
    if not xlsx_files:
        print(f"No extracted_data_*.xlsx files found in {SERVICES_DIR}")
    for xlsx_file in xlsx_files:
        process_xlsx_file(xlsx_file)
