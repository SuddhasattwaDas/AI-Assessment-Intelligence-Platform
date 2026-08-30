from pathlib import Path

import pytesseract
from PIL import Image

from app.core.config import settings
from app.domain.document import Document
from app.domain.ocr import (
    OCRResult,
    OCRTextBlock,
)


class OCRService:
    """
    Performs OCR while preserving
    text position information.
    """

    def __init__(self):

        if settings.TESSERACT_CMD:

            pytesseract.pytesseract.tesseract_cmd = (
                settings.TESSERACT_CMD
            )

    def process_document(
        self,
        document: Document,
    ) -> list[OCRResult]:

        results: list[OCRResult] = []

        for page in document.pages:

            result = self.process_page(
                image_path=page.image_path,
                page_number=page.page_number,
            )

            results.append(result)

        return results

    def process_page(
        self,
        image_path: str,
        page_number: int,
    ) -> OCRResult:

        path = Path(image_path)

        if not path.exists():

            raise FileNotFoundError(
                f"OCR image not found: {image_path}"
            )

        with Image.open(path) as image:

            image = image.convert(
                "RGB"
            )

            data = pytesseract.image_to_data(
                image,
                output_type=pytesseract.Output.DICT,
            )

        text_blocks: list[
            OCRTextBlock
        ] = []

        valid_confidences = []

        for index in range(
            len(data["text"])
        ):

            text = data["text"][index].strip()

            try:

                confidence = float(
                    data["conf"][index]
                )

            except (
                ValueError,
                TypeError,
            ):

                confidence = -1

            if not text:
                continue

            if confidence < 0:
                continue

            block = OCRTextBlock(
                text=text,
                confidence=round(
                    confidence,
                    2,
                ),
                x=data["left"][index],
                y=data["top"][index],
                width=data["width"][index],
                height=data["height"][index],
            )

            text_blocks.append(
                block
            )

            valid_confidences.append(
                confidence
            )

        full_text = " ".join(
            block.text
            for block in text_blocks
        )

        average_confidence = 0.0

        if valid_confidences:

            average_confidence = (
                sum(valid_confidences)
                / len(valid_confidences)
            )

        return OCRResult(
            page_number=page_number,
            image_path=image_path,
            text=full_text,
            confidence=round(
                average_confidence,
                2,
            ),
            blocks=text_blocks,
        )


ocr_service = OCRService()