from pathlib import Path

import fitz
import pytesseract

from PIL import Image

try:
    from app.core.config import settings
    if settings.TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
except Exception:
    pass


class OCRService:

    @staticmethod
    def extract_pdf_text(
        pdf_path: str
    ) -> str:

        document = fitz.open(pdf_path)

        pages = []

        for page in document:

            text = page.get_text(
                "text"
            ).strip()

            if text:
                pages.append(text)

        document.close()

        return "\n".join(pages)

    @staticmethod
    def extract_with_ocr(
        pdf_path: str
    ) -> str:

        document = fitz.open(pdf_path)

        extracted_pages = []

        for page in document:

            pix = page.get_pixmap(
                matrix=fitz.Matrix(
                    2,
                    2
                )
            )

            image = Image.frombytes(
                "RGB",
                [
                    pix.width,
                    pix.height
                ],
                pix.samples
            )

            text = pytesseract.image_to_string(
                image,
                config="--psm 6"
            )

            extracted_pages.append(text)

        document.close()

        return "\n".join(
            extracted_pages
        )

    @classmethod
    def process_pdf(
        cls,
        pdf_path: str,
        minimum_text_length: int = 100
    ) -> str:

        text = cls.extract_pdf_text(
            pdf_path
        )

        if len(text.strip()) >= minimum_text_length:
            return text

        return cls.extract_with_ocr(
            pdf_path
        )