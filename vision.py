import os, pathlib, pytesseract
from PIL import Image

for p in [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
          r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]:
    if pathlib.Path(p).exists():
        pytesseract.pytesseract.tesseract_cmd = p
        break


def read_image(file):
    """Return the text found in an image (path or file-like object)."""
    text = pytesseract.image_to_string(Image.open(file))
    return " ".join(text.split())