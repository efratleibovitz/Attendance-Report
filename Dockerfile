# שלב 1: תמונת בסיס - Python על Ubuntu
FROM python:3.11-slim

# שלב 2: התקנת system dependencies
# tesseract = מנוע OCR
# tesseract-ocr-heb = חבילת שפה עברית
# libgl1 + libglib2.0 = נדרש ל-OpenCV/PIL
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-heb \
    tesseract-ocr-eng \
    libgl1 \
    libglib2.0-0 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# שלב 3: הגדרת תיקיית עבודה בתוך ה-container
WORKDIR /app

# שלב 3.5: הגדרת environment variable ל-Tesseract
ENV TESSERACT_CMD=/usr/bin/tesseract

# שלב 4: העתקת הפרויקט והתקנתו כ-package
COPY . .
RUN pip install --no-cache-dir --trusted-host pypi.org --trusted-host files.pythonhosted.org --upgrade setuptools && \
    pip install --no-cache-dir --trusted-host pypi.org --trusted-host files.pythonhosted.org .

# שלב 6: ENTRYPOINT - כשמריצים את ה-container, זה מה שרץ
ENTRYPOINT ["python", "cli/main.py"]
