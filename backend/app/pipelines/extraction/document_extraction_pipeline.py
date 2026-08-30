from pathlib import Path

from app.domain.document import (
    Document,
    Page,
)
from app.providers.ocr.line_builder import (
    ocr_line_builder,
)
from app.providers.ocr.tesseract_extractor import (
    tesseract_extractor,
)
from app.providers.pdf.native_pdf_extractor import (
    native_pdf_extractor,
)


class DocumentExtractionPipeline:
    """
    Combines:

    1. Native PDF extraction
    2. OCR extraction
    3. OCR line reconstruction

    VLM fusion will be added later.
    """

    def extract(
        self,
        document: Document,
    ) -> Document:

        source_path = Path(
            document.metadata["source_path"]
        )

        is_pdf = (
            source_path.suffix.lower()
            == ".pdf"
        )

        # --------------------------------------------------
        # 1. Native PDF extraction
        # --------------------------------------------------

        native_results = {}

        if is_pdf:

            page_dimensions = {
                page.page_number: (
                    page.width,
                    page.height,
                )
                for page in document.pages
            }

            native_results = (
                native_pdf_extractor.extract(
                    pdf_path=str(source_path),

                    page_dimensions=(
                        page_dimensions
                    ),

                    render_dpi=(
                        document.pages[0]
                        .metadata
                        .get(
                            "render_dpi",
                            200,
                        )
                    ),
                )
            )

        # --------------------------------------------------
        # 2. OCR extraction
        # --------------------------------------------------

        for page in document.pages:

            # Native PDF elements
            native_elements = (
                native_results.get(
                    page.page_number,
                    [],
                )
            )

            # OCR word extraction
            ocr_words = (
                tesseract_extractor.extract(
                    image_path=(
                        page.image_path
                    ),
                    page_number=(
                        page.page_number
                    ),
                )
            )

            # Reconstruct words into lines
            ocr_lines = (
                ocr_line_builder.build_lines(
                    ocr_words
                )
            )

            # --------------------------------------------------
            # 3. Store extraction results separately
            #
            # We do NOT merge them yet.
            # Fusion logic comes next.
            # --------------------------------------------------

            page.metadata[
                "native_elements"
            ] = native_elements

            page.metadata[
                "ocr_words"
            ] = ocr_words

            page.metadata[
                "ocr_lines"
            ] = ocr_lines

        return document


document_extraction_pipeline = (
    DocumentExtractionPipeline()
)