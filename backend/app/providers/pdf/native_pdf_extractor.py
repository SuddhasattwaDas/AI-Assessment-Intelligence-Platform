from pathlib import Path

import pymupdf

from app.domain.document import (
    BoundingBox,
    DocumentElement,
)
from app.domain.enums import (
    ElementType,
    ExtractionSource,
)


class NativePDFExtractor:
    """
    Extract embedded text from digital PDFs.

    Important:
    PyMuPDF uses PDF coordinates, while OCR uses
    normalized PNG pixel coordinates.

    This extractor converts PDF coordinates into
    normalized image coordinates so both OCR and
    native PDF elements can later be used together.
    """

    def extract(
        self,
        pdf_path: str,
        page_dimensions: dict[int, tuple[int, int]],
    ) -> dict[int, list[DocumentElement]]:

        source_path = Path(pdf_path)

        if not source_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {pdf_path}"
            )

        results: dict[int, list[DocumentElement]] = {}

        pdf = pymupdf.open(source_path)

        try:
            for page_index, page in enumerate(pdf):

                page_number = page_index + 1

                # Dimensions of the normalized PNG page
                image_width, image_height = (
                    page_dimensions[page_number]
                )

                # Original PDF dimensions
                pdf_width = page.rect.width
                pdf_height = page.rect.height

                # Convert PDF coordinates → PNG coordinates
                scale_x = image_width / pdf_width
                scale_y = image_height / pdf_height

                elements: list[DocumentElement] = []

                # Extract text blocks with coordinates
                blocks = page.get_text("blocks")

                for block_index, block in enumerate(blocks):

                    x0, y0, x1, y1, text, *rest = block

                    text = text.strip()

                    if not text:
                        continue

                    # Convert PDF bbox to normalized image bbox
                    bbox = BoundingBox(
                        x=x0 * scale_x,
                        y=y0 * scale_y,
                        width=(x1 - x0) * scale_x,
                        height=(y1 - y0) * scale_y,
                    )

                    element = DocumentElement(
                        id=(
                            f"native_pdf_"
                            f"{page_number}_"
                            f"{block_index}"
                        ),
                        element_type=ElementType.TEXT,
                        bbox=bbox,
                        source=ExtractionSource.NATIVE_PDF,
                        content=text,
                        confidence=1.0,
                        metadata={
                            "page_number": page_number,
                            "block_index": block_index,
                            "coordinate_space": "normalized_image",
                        },
                    )

                    elements.append(element)

                results[page_number] = elements

        finally:
            pdf.close()

        return results


native_pdf_extractor = NativePDFExtractor()