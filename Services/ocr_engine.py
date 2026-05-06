import io
import os
from collections import defaultdict
import pytesseract
import fitz
import numpy as np
from PIL import Image, ImageFilter, ImageOps

TESSERACT_EXE = os.environ.get('TESSERACT_CMD', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
if os.path.exists(TESSERACT_EXE):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_EXE


def _enhance_image(img: Image.Image) -> Image.Image:
    # 1. גווני אפור
    img = img.convert('L')

    # 2. הגדלה x2 לפני כל עיבוד - OCR עובד טוב יותר על תמונות גדולות
    img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)

    # 3. שיפור ניגודיות
    img = ImageOps.autocontrast(img, cutoff=2)

    # 4. הסרת רעש עם MedianFilter
    img = img.filter(ImageFilter.MedianFilter(size=3))

    # 5. Threshold - הופך לשחור/לבן נקי, מוחק רקע אפור
    arr = np.array(img)
    threshold = _otsu_threshold(arr)
    arr = np.where(arr > threshold, 255, 0).astype(np.uint8)
    img = Image.fromarray(arr)

    # 6. הסרת נקודות רעש קטנות (denoise)
    img = img.filter(ImageFilter.MinFilter(size=3))
    img = img.filter(ImageFilter.MaxFilter(size=3))

    return img


def _otsu_threshold(arr: np.ndarray) -> int:
    """מחשב threshold אוטומטי לפי שיטת Otsu."""
    hist, _ = np.histogram(arr.flatten(), bins=256, range=(0, 256))
    total = arr.size
    sum_all = np.dot(np.arange(256), hist)
    sum_bg, w_bg, max_var, threshold = 0.0, 0.0, 0.0, 128
    for t in range(256):
        w_bg += hist[t]
        if w_bg == 0:
            continue
        w_fg = total - w_bg
        if w_fg == 0:
            break
        sum_bg += t * hist[t]
        mean_bg = sum_bg / w_bg
        mean_fg = (sum_all - sum_bg) / w_fg
        var = w_bg * w_fg * (mean_bg - mean_fg) ** 2
        if var > max_var:
            max_var, threshold = var, t
    return threshold


def _reconstruct_lines(data) -> str:
    lines: dict = defaultdict(list)
    for i, text in enumerate(data.get('text', [])):
        word = str(text or '').strip()
        if not word:
            continue
        try:
            conf = int(data.get('conf', [])[i])
        except Exception:
            conf = -1
        if conf < 15:
            continue
        block = data.get('block_num', [])[i]
        line  = data.get('line_num', [])[i]
        top   = int(data.get('top', [])[i] or 0)
        lines[(block, line, top)].append(word)
    return '\n'.join(' '.join(words) for _, words in sorted(lines.items()))


def get_pdf_text(pdf_path: str) -> str:
    """מקבל נתיב ל-PDF, מחזיר את הטקסט המלא שחולץ ע"י OCR."""
    doc = fitz.open(pdf_path)
    pages_text = []
    for page in doc:
        pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
        img = _enhance_image(Image.open(io.BytesIO(pix.tobytes('png'))))
        # מריץ שני passes - psm 6 (טבלה) + psm 4 (עמודות) - ומאחד
        text_psm6 = _reconstruct_lines(pytesseract.image_to_data(
            img, lang='heb+eng', config='--oem 1 --psm 6',
            output_type=pytesseract.Output.DICT,
        ))
        text_psm4 = _reconstruct_lines(pytesseract.image_to_data(
            img, lang='heb+eng', config='--oem 1 --psm 4',
            output_type=pytesseract.Output.DICT,
        ))
        # בחר את הטקסט עם יותר תאריכים
        import re
        dates6 = len(re.findall(r'\d{1,2}[/.]\d{1,2}[/.]\d{2,4}', text_psm6))
        dates4 = len(re.findall(r'\d{1,2}[/.]\d{1,2}[/.]\d{2,4}', text_psm4))
        page_text = text_psm4 if dates4 > dates6 else text_psm6
        if page_text.strip():
            pages_text.append(page_text)
    doc.close()
    return '\n'.join(pages_text)
