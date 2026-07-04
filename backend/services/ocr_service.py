import logging
import os
import pytesseract
from PIL import Image
import pymupdf

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"csv", "txt", "png", "jpg", "jpeg", "pdf"}

def extract_text_from_file(file_path: str) -> str:
    if not os.path.isfile(file_path):
        logger.error("File not found: %s", file_path)
        return ""

    ext = os.path.splitext(file_path)[1].lower().lstrip(".")
    if ext not in ALLOWED_EXTENSIONS:
        logger.warning("Unsupported extension '%s' for file: %s", ext, file_path)
        return ""

    if ext in ("csv", "txt"):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    text = ""
    if ext in ("png", "jpg", "jpeg"):
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
        except Exception as e:
            logger.error("OCR error for %s: %s", file_path, str(e))

    elif ext == "pdf":
        try:
            doc = pymupdf.open(file_path)
            for page in doc:
                page_text = page.get_text()
                if not page_text.strip():
                    pix = page.get_pixmap()
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    page_text = pytesseract.image_to_string(img)
                text += page_text + "\n"
        except Exception as e:
            logger.error("PDF extraction error for %s: %s", file_path, str(e))

    return text.strip()
