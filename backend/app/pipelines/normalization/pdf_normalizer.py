from pathlib import Path

import fitz  # PyMuPDF

from app.core.config import settings
from app.domain.document import Page


class PDFNormalizer:
    """
    Converts every PDF page into a high-quality PNG image.

    PyMuPDF is also kept available later for native text
    extraction and PDF block coordinates.
    """

    def normalize(
        self,
        file_path: str,
        output_dir: Path,
    ) -> list[Page]:

        source_path = Path(file_path)

        if not source_path.exists():
            raise FileNotFoundError(
                f"PDF not found: {file_path}"
            )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        pages: list[Page] = []

        pdf = fitz.open(source_path)

        try:
            zoom = settings.PAGE_RENDER_DPI / 72

            matrix = fitz.Matrix(
                zoom,
                zoom,
            )

            for index, pdf_page in enumerate(pdf):

                pixmap = pdf_page.get_pixmap(
                    matrix=matrix,
                    alpha=False,
                )

                page_number = index + 1

                image_path = (
                    output_dir
                    / f"page_{page_number:03d}.png"
                )

                pixmap.save(str(image_path))

                pages.append(
                    Page(
                        page_number=page_number,
                        image_path=str(
                            image_path.resolve()
                        ),
                        width=pixmap.width,
                        height=pixmap.height,
                        metadata={
                            "source_type": "pdf",
                            "pdf_page_index": index,
                            "render_dpi": (
                                settings.PAGE_RENDER_DPI
                            ),
                        },
                    )
                )

        finally:
            pdf.close()

        return pages


pdf_normalizer = PDFNormalizer()