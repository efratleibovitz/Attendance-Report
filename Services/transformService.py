import pytesseract
from pdf2image import convert_from_path
import re
import os
from dataclasses import dataclass
from typing import List

# --- 1. הגדרות נתיבים ---
TESSERACT_EXE = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
POPPLER_BIN = r'C:\Users\User\Downloads\Release-25.12.0-0\poppler-25.12.0\Library\bin'

pytesseract.pytesseract.tesseract_cmd = TESSERACT_EXE

@dataclass
class AttendanceRow:
    date: str
    start_time: str
    end_time: str
    total: str

class TransformService:
    
    def identify_report_type(self, text: str) -> str:
        """מזהה אם זה דוח מסוג A או B"""
        if "125%" in text or "מקום" in text:
            return "Type_A"
        return "Type_B"


    def extract_rows(self, text: str, doc_type: str) -> List[AttendanceRow]:
        rows = []
        
        # 1. נמצא את כל התאריכים בדו"ח
        # תאריך הוא ה"עוגן" שלנו
        date_matches = list(re.finditer(r"(\d{1,2}/\d{1,2}/\d{2,4})", text))
        
        for i, match in enumerate(date_matches):
            date_str = match.group(1)
            start_pos = match.end()
            
            # הגדרת הגבול של החיפוש - עד התאריך הבא או עד 300 תווים קדימה
            end_pos = date_matches[i+1].start() if i+1 < len(date_matches) else start_pos + 300
            
            # הקטע של הטקסט ששייך לתאריך הזה
            chunk = text[start_pos:end_pos]
            
            # חילוץ שעות מתוך הקטע
            times = re.findall(r"(\d{1,2}:\d{2})", chunk)
            
            # חילוץ סה"כ (מספר עשרוני שאינו שעה)
            # מחפש מספר כמו 7.50 או 3.00
            totals = re.findall(r"(?<![:\d])(\d{1,2}[\.,]\d{2})(?![:\d])", chunk)
            
            # ארגון הנתונים לפי סוג הדו"ח
            if doc_type == "Type_A":
                # בדו"ח A (גליליון וכו') הסדר הוא בד"כ: כניסה, יציאה, ואז סה"כ
                start_t = times[0] if len(times) > 0 else ""
                end_t = times[1] if len(times) > 1 else ""
                total_val = totals[0] if len(totals) > 0 else ""
            else:
                # בדו"ח B (הנשר וכו') הסדר בטקסט לפעמים הפוך (סה"כ מופיע לפני השעות)
                # לכן ניקח את השעות לפי הסדר שהן מופיעות
                start_t = times[0] if len(times) > 0 else ""
                end_t = times[1] if len(times) > 1 else ""
                total_val = totals[0] if len(totals) > 0 else ""

            # רק אם מצאנו לפחות נתון אחד חוץ מהתאריך, נוסיף את השורה
            if start_t or end_t or total_val:
                rows.append(AttendanceRow(
                    date=date_str,
                    start_time=start_t,
                    end_time=end_t,
                    total=total_val.replace(',', '.')
                ))
        
        return rows

    def process_file(self, pdf_path: str):
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"הקובץ לא נמצא: {pdf_path}")

        # שימוש ב-psm 11 - הכי טוב לטבלאות שהתפרקו
        pages = convert_from_path(pdf_path, poppler_path=POPPLER_BIN)
        full_raw_text = ""
        for page in pages:
            full_raw_text += pytesseract.image_to_string(page, lang='heb+eng', config='--psm 11')
        
        doc_type = self.identify_report_type(full_raw_text)
        extracted_data = self.extract_rows(full_raw_text, doc_type)
        
        return {
            "type": doc_type,
            "data": extracted_data,
            "raw": full_raw_text
        }
    

if __name__ == "__main__":
    service = TransformService()
    
    # הגדרת תיקיית העבודה
    base_dir = os.path.dirname(os.path.abspath(__file__))
    repo_dir = os.path.join(base_dir, "..", "Repositories")
    
    # רשימת הקבצים לעיבוד
    files_to_process = ["a_r_9.pdf", "a_r_25.pdf", "n_r_5_n.pdf", "n_r_10_n.pdf"]

    for file_name in files_to_process:
        path_to_file = os.path.normpath(os.path.join(repo_dir, file_name))
        output_text_file = os.path.join(base_dir, f"extracted_data_{file_name.replace('.pdf', '.txt')}")

        print(f"\n--- מעבד את הקובץ: {file_name} ---")

        try:
            result = service.process_file(path_to_file)
            
            with open(output_text_file, "w", encoding="utf-8") as f:
                f.write(f"--- תוצאות עבור קובץ: {file_name} ---\n")
                f.write(f"סוג דוח: {result['type']}\n")
                f.write("-" * 50 + "\n")
                
                if not result['data']:
                    print(f"⚠️ אזהרה: לא נמצאו שורות נתונים בקובץ {file_name}")
                
                for row in result['data']:
                    line = f"תאריך: {row.date} | כניסה: {row.start_time} | יציאה: {row.end_time} | סהכ: {row.total}"
                    f.write(line + "\n")
                    print(line)

            print(f"✅ הצלחתי! נמצאו {len(result['data'])} שורות.")

        except Exception as e:
            print(f"❌ שגיאה בעיבוד {file_name}: {e}")