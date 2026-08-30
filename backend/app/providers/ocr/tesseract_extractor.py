from pathlib import Path

import pytesseract
from pytesseract import Output

from app.core.config import settings
from app.domain.document import (
    BoundingBox,
    DocumentElement,
)
from app.domain.enums import (
    ElementType,
    ExtractionSource,
)


class TesseractExtractor:
    """
    OCR extraction with word-level bounding boxes.

    Used for:
    - Scanned question papers
    - Image documents
    - OCR fallback
    - Confidence comparison
    """

    def __init__(self):

        if settings.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = (
                settings.TESSERACT_CMD
            )

    def extract(
        self,
        image_path: str,
        page_number: int,
    ) -> list[DocumentElement]:

        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        data = pytesseract.image_to_data(
            str(path),
            output_type=Output.DICT,
            config="--oem 3 --psm 6",
        )

        elements = []

        total_items = len(
            data["text"]
        )

        for index in range(total_items):

            text = (
                data["text"][index]
                .strip()
            )

            if not text:
                continue

            try:
                confidence = float(
                    data["conf"][index]
                )
            except (
                ValueError,
                TypeError,
            ):
                confidence = -1

            if confidence < (
                settings.OCR_MIN_CONFIDENCE
            ):
                continue

            x = data["left"][index]
            y = data["top"][index]

            width = data["width"][index]
            height = data["height"][index]

            bbox = BoundingBox(
                x=x,
                y=y,
                width=width,
                height=height,
            )

            elements.append(
                DocumentElement(
                    id=(
                        f"ocr_"
                        f"{page_number}_"
                        f"{index}"
                    ),
                    element_type=ElementType.TEXT,
                    bbox=bbox,
                    source=ExtractionSource.OCR,
                    content=text,
                    confidence=confidence / 100,
                    metadata={
                        "page_number": page_number,

                        "block_num": (
                            data["block_num"][index]
                        ),

                        "par_num": (
                            data["par_num"][index]
                        ),

                        "line_num": (
                            data["line_num"][index]
                        ),

                        "word_num": (
                            data["word_num"][index]
                        ),
                    },
                )
            )

        return elements


tesseract_extractor = TesseractExtractor()