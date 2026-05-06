# 📋 Correct Reports - מערכת עיבוד דוחות נוכחות

מערכת לחילוץ, עיבוד והמרת דוחות נוכחות מ-PDF לפורמטים HTML ו-Excel.

---

## 🚀 הרצה מהירה עם Docker (מומלץ)

לא צריך להתקין כלום חוץ מ-Docker!

### שלב 1 - התקנת Docker
אם Docker לא מותקן:
- הורד מ: https://www.docker.com/products/docker-desktop
- התקן והפעל את **Docker Desktop**
- וודא שהאייקון בשורת המשימות ירוק ✅

### שלב 2 - בנייה (פעם אחת בלבד)
```bash
docker build -t attendance-report .
```
> ⏳ הבנייה הראשונה לוקחת כ-5-10 דקות

### שלב 3 - הרצה
```bash
docker run --rm -v "${PWD}/data:/data" attendance-report /data/inputs/YOUR_FILE.pdf -o /data/outputs/
```
החלף `YOUR_FILE.pdf` בשם הקובץ שלך.

**דוגמה:**
```bash
docker run --rm -v "${PWD}/data:/data" attendance-report /data/inputs/a_r_25.pdf -o /data/outputs/
```

### פלט
הקבצים יישמרו ב-`data/outputs/`:
- `YOUR_FILE.xlsx` — נתוני הנוכחות בטבלה
- `YOUR_FILE.html` — דוח מעוצב
- `audit.log` — יומן validation

---

## 🐍 הרצה ללא Docker (Python ישירות)

### דרישות מקדימות
- Python 3.11+
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) עם חבילת עברית

### התקנה
```bash
pip install -r requirements.txt
```

### שלב 1 - חילוץ נתונים מה-PDF
```bash
python services/transformService.py
```
הקבצים יישמרו ב-`data/outputs/`

### שלב 2 - יצירת דוחות HTML
```bash
python main.py
```

---

## 📁 מבנה הפרויקט

```
correct reports/
├── cli/                    ← נקודת כניסה ל-Docker
├── data/
│   ├── inputs/             ← PDFs לעיבוד
│   └── outputs/            ← פלט (xlsx, html, audit.log)
├── Entities/               ← מודל הנתונים (AttendanceRow)
├── parsers/                ← Template Method - ParserA / ParserB
├── renderers/              ← יצירת HTML
├── services/               ← OCR + חילוץ נתונים
├── strategies/             ← Strategy Pattern + Validation
├── Dockerfile
└── requirements.txt
```

---

## 🏗️ ארכיטקטורה

| Pattern | מיקום | תיאור |
|---|---|---|
| Template Method | `parsers/` | `BaseParser.parse()` מגדיר רצף קבוע |
| Strategy | `strategies/report_strategies.py` | TypeA/TypeB ללא if/else |
| Decorator | `strategies/validating_decorator.py` | Validation + Audit על כל שורה |

---

## ⚠️ פתרון בעיות נפוצות

**שגיאת SSL בזמן `docker build`:**
כבר מטופל ב-Dockerfile עם `--trusted-host`

**Tesseract לא נמצא (הרצה ללא Docker):**
וודא שהנתיב ב-`services/ocr_engine.py` מצביע על ההתקנה שלך:
```python
TESSERACT_EXE = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```
