from pathlib import Path

import fitz
from PIL import Image

from app.domain.document import (
    Document,
    DocumentPage,
)


class DocumentNormalizer:
    """
    Converts uploaded PDF or image documents into a
    unified page-based image representation.
    """

    SUPPORTED_IMAGE_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    def normalize_document(
        self,
        file_path: str,
        assessment_id: str,
        document_type: str,
    ) -> Document:
        from app.core.config import settings

        source_path = Path(file_path)

        if not source_path.exists():
            raise FileNotFoundError(
                f"File not found: {source_path}"
            )

        output_dir = (
            Path(settings.PROCESSED_DIR)
            / assessment_id
            / document_type
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        suffix = source_path.suffix.lower()

        if suffix == ".pdf":

            pages = self._normalize_pdf(
                source_path=source_path,
                output_dir=output_dir,
            )

        elif suffix in self.SUPPORTED_IMAGE_EXTENSIONS:

            pages = self._normalize_image(
                source_path=source_path,
                output_dir=output_dir,
            )

        else:
            raise ValueError(
                f"Unsupported document type: {suffix}"
            )

        return Document(
            filename=source_path.name,
            original_path=str(
                source_path.resolve()
            ),
            pages=pages,
        )

    def _normalize_pdf(
        self,
        source_path: Path,
        output_dir: Path,
    ) -> list[DocumentPage]:
        from app.core.config import settings

        pdf_document = fitz.open(source_path)

        pages: list[DocumentPage] = []

        zoom = (
            settings.PAGE_RENDER_DPI / 72
        )

        matrix = fitz.Matrix(
            zoom,
            zoom,
        )

        try:

            for index, page in enumerate(
                pdf_document
            ):

                pixmap = page.get_pixmap(
                    matrix=matrix,
                    alpha=False,
                )

                page_number = index + 1

                output_path = (
                    output_dir
                    / f"page_{page_number}.png"
                )

                pixmap.save(
                    str(output_path)
                )

                with Image.open(
                    output_path
                ) as image:

                    width, height = image.size

                pages.append(
                    DocumentPage(
                        page_number=page_number,
                        image_path=str(
                            output_path.resolve()
                        ),
                        width=width,
                        height=height,
                        original_page_number=page_number,
                    )
                )

        finally:

            pdf_document.close()

        return pages

    def _normalize_image(
        self,
        source_path: Path,
        output_dir: Path,
    ) -> list[DocumentPage]:

        output_path = (
            output_dir
            / "page_1.png"
        )

        with Image.open(
            source_path
        ) as image:

            image = image.convert(
                "RGB"
            )

            image.save(
                output_path,
                format="PNG",
            )

            width, height = image.size

        return [
            DocumentPage(
                page_number=1,
                image_path=str(
                    output_path.resolve()
                ),
                width=width,
                height=height,
                original_page_number=1,
            )
        ]


document_normalizer = DocumentNormalizer()