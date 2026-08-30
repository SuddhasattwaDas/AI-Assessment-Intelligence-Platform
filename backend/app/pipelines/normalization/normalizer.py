from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.domain.document import Document
from app.pipelines.normalization.image_normalizer import (
    image_normalizer,
)
from app.pipelines.normalization.pdf_normalizer import (
    pdf_normalizer,
)


class DocumentNormalizer:
    """
    Entry point for document normalization.

    Detects whether the uploaded file is a PDF or image
    and converts it into a universal Document object.
    """

    IMAGE_SUFFIXES = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    def normalize(
        self,
        file_path: str,
        original_filename: str,
        assessment_id: str,
        document_name: str,
    ) -> Document:

        source_path = Path(file_path)

        if not source_path.exists():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        suffix = source_path.suffix.lower()

        output_dir = (
            settings.processed_dir
            / assessment_id
            / document_name
        )

        if suffix == ".pdf":

            pages = pdf_normalizer.normalize(
                file_path=file_path,
                output_dir=output_dir,
            )

        elif suffix in self.IMAGE_SUFFIXES:

            pages = image_normalizer.normalize(
                file_path=file_path,
                output_dir=output_dir,
            )

        else:
            raise ValueError(
                f"Unsupported document type: {suffix}"
            )

        return Document(
            id=str(uuid4()),
            original_filename=original_filename,
            pages=pages,
            metadata={
                "source_path": str(
                    source_path.resolve()
                ),
                "document_name": document_name,
            },
        )


document_normalizer = DocumentNormalizer()