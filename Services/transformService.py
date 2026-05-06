import re
import os
from typing import List
from dataclasses import dataclass
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from Entities.rules import PARSER_RULES
from Entities.exceptions import ClassificationError
from Entities.logger import get_logger

logger = get_logger(__name__)

HEADER_FILL = PatternFill("solid", fgColor="4472C4")
ALT_FILL    = PatternFill("solid", fgColor="D9E1F2")
THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"),  bottom=Side(style="thin")
)


@dataclass
class AttendanceRow:
    date: str
    start_time: str
    end_time: str
    total: str


class TransformService:

    def __init__(self, ocr_func=None):
        """מקבל פונקציית OCR כ-dependency - בטסטים מזריקים fake."""
        if ocr_func is None:
            try:
                from services.ocr_engine import get_pdf_text
            except ModuleNotFoundError:
                from ocr_engine import get_pdf_text
            ocr_func = get_pdf_text
        self._ocr_func = ocr_func

    def identify_report_type(self, text: str) -> str:
        from Entities.exceptions import ClassificationError
        content_lines = [l for l in text.splitlines() if l.strip()]
        if not content_lines:
            raise ClassificationError("הטקסט ריק - לא ניתן לסווג את סוג הדוח")
        pipe_lines = [l for l in content_lines if '|' in l]
        if len(pipe_lines) / len(content_lines) >= 0.4:
            return "Type_B"
        keywords_a = ['125%', '150%', 'שבת', 'נ.ע. הנשר', '100%']
        if any(k in text for k in keywords_a):
            return "Type_A"
        return "Type_B"

    def extract_rows(self, text: str, doc_type: str) -> List[AttendanceRow]:
        rows = []
        date_matches = list(re.finditer(r"(\d{1,2}[/.]\d{1,2}[/.]\d{2,4})", text))

        if doc_type == "Type_A":
            # חלץ כל זוגות כניסה+יציאה מהטקסט כולו
            time_pattern = re.compile(r'\b(\d{1,2}[:.][0-5]\d)\b')
            all_times = [m.group(1).replace('.', ':') for m in time_pattern.finditer(text)
                         if m.group(1).replace('.', ':') != '00:30']

            entry_times = [t for t in all_times if PARSER_RULES.min_entry_hour <= int(t.split(':')[0]) <= PARSER_RULES.max_entry_hour]
            exit_times  = [t for t in all_times if PARSER_RULES.min_exit_hour  <= int(t.split(':')[0]) <= PARSER_RULES.max_exit_hour]

            # בנה רשימת תאריכים לפי סדר הופעה בטקסט
            date_list = [m.group(0) for m in re.finditer(r'\d{1,2}[/.]\d{1,2}[/.]\d{2,4}', text)]

            for idx, (entry, exit_) in enumerate(zip(entry_times, exit_times)):
                date_str = date_list[idx] if idx < len(date_list) else ''
                rows.append(AttendanceRow(
                    date=date_str,
                    start_time=entry,
                    end_time=exit_,
                    total=''
                ))
        else:
            for i, match in enumerate(date_matches):
                date_str = match.group(1)
                start_pos = match.end()
                end_pos = date_matches[i+1].start() if i+1 < len(date_matches) else start_pos + 600
                chunk = text[start_pos:end_pos]

                times = re.findall(r"\b(\d{1,2}[:.][0-5]\d)\b", chunk)
                times = [t.replace('.', ':') for t in times if t != '00:30']
                totals = re.findall(r"(?<![:.\d])(\d{1,2}[.,]\d{2})(?![:.\d])", chunk)

                start_t   = times[0] if len(times) > 0 else ""
                end_t     = times[1] if len(times) > 1 else ""
                total_val = totals[0] if totals else ""

                if start_t and end_t:
                    rows.append(AttendanceRow(
                        date=date_str,
                        start_time=start_t,
                        end_time=end_t,
                        total=total_val.replace(',', '.')
                    ))
        return rows

    def extract_summary(self, text: str, doc_type: str) -> dict:
        summary = {}
        if doc_type == "Type_A":
            # מחפש את מספר הימים
            m = re.search(r'(\d+)\s+ימים', text)
            if m:
                summary['total_days'] = m.group(1)
            # מחפש את סהכ השעות - המספר הגדול ביותר עם נקודה עשרונית
            totals = re.findall(r'(?<![:.\d])(\d{2,3}\.\d{2})(?![:.\d])', text)
            if totals:
                summary['total_hours'] = max(totals, key=lambda x: float(x))
        else:
            m = re.search(r'סה"כ\s+ימי\s+עבודה[:\s]+(\d+)', text)
            if m:
                summary['total_days'] = m.group(1)
            m = re.search(r'שעות\s+([\d.]+)\s*\|', text)
            if not m:
                m = re.search(r'([\d.]+)\s+שעות', text)
            if m:
                summary['total_hours'] = m.group(1)
        return summary

    def save_to_xlsx(self, result: dict, output_path: str):
        rows = result['data']
        report_type = result['type']
        summary = result['summary']

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "נתוני נוכחות"
        ws.sheet_view.rightToLeft = True

        # שורת כותרת
        ws.merge_cells("A1:D1")
        title = ws["A1"]
        title.value = f"דוח נוכחות | סוג: {report_type}"
        title.font = Font(bold=True, size=13, color="FFFFFF", name="Calibri")
        title.alignment = Alignment(horizontal="center", vertical="center", readingOrder=2)
        title.fill = PatternFill("solid", fgColor="1F3864")
        ws.row_dimensions[1].height = 28

        # שורת כותרות
        headers = ["תאריך", "כניסה", "יציאה", 'סה"כ', "סוג דוח"]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col, value=h)
            cell.font = Font(bold=True, color="FFFFFF", name="Calibri")
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center", readingOrder=2)
            cell.border = THIN_BORDER
        ws.row_dimensions[2].height = 22

        # שורות נתונים
        for r_idx, row in enumerate(rows, start=3):
            fill = ALT_FILL if r_idx % 2 == 0 else None
            for col, val in enumerate([row.date, row.start_time, row.end_time, row.total, report_type], 1):
                cell = ws.cell(row=r_idx, column=col, value=val)
                cell.font = Font(name="Calibri")
                cell.alignment = Alignment(horizontal="center", vertical="center", readingOrder=2)
                cell.border = THIN_BORDER
                if fill:
                    cell.fill = fill

        # שורת סיכום
        summary_row = len(rows) + 3
        ws.cell(row=summary_row, column=1, value="סיכום").font = Font(bold=True)
        ws.cell(row=summary_row, column=2, value=f"ימים: {summary.get('total_days', '')}")
        ws.cell(row=summary_row, column=3, value=f"שעות: {summary.get('total_hours', '')}")

        for col, width in zip(range(1, 6), [16, 12, 12, 12, 12]):
            ws.column_dimensions[get_column_letter(col)].width = width

        wb.save(output_path)

    def process_file(self, pdf_path: str):
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"הקובץ לא נמצא: {pdf_path}")

        full_raw_text = self._ocr_func(pdf_path)

        doc_type = self.identify_report_type(full_raw_text)
        extracted_data = self.extract_rows(full_raw_text, doc_type)
        summary = self.extract_summary(full_raw_text, doc_type)

        return {
            "type": doc_type,
            "data": extracted_data,
            "summary": summary,
            "raw": full_raw_text
        }


if __name__ == "__main__":
    service = TransformService()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    inputs_dir  = os.path.normpath(os.path.join(base_dir, "..", "data", "inputs"))
    outputs_dir = os.path.normpath(os.path.join(base_dir, "..", "data", "outputs"))
    os.makedirs(outputs_dir, exist_ok=True)
    files_to_process = ["a_r_9.pdf", "a_r_25.pdf", "n_r_5_n.pdf", "n_r_10_n.pdf"]

    for file_name in files_to_process:
        path_to_file = os.path.join(inputs_dir, file_name)
        output_xlsx = os.path.join(outputs_dir, f"extracted_data_{file_name.replace('.pdf', '.xlsx')}")
        logger.info(f"מעבד את הקובץ: {file_name}")
        try:
            result = service.process_file(path_to_file)
            service.save_to_xlsx(result, output_xlsx)
            logger.info(f"נשמר: {output_xlsx} ({len(result['data'])} שורות)")
        except Exception as e:
            logger.error(f"שגיאה בעיבוד {file_name}: {e}")
