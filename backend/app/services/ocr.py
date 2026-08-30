from pathlib import Path

from pypdf import PdfReader


class OCRService:

    def extract_text(
        self,
        file_path: str | Path
    ) -> dict:

        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(
                f"File not found: {file_path}"
            )

        if file_path.suffix.lower() != ".pdf":
            raise ValueError(
                "Only PDF files are currently supported"
            )

        reader = PdfReader(str(file_path))

        pages = []

        for page_number, page in enumerate(
            reader.pages,
            start=1
        ):

            text = page.extract_text() or ""

            pages.append({
                "page_number": page_number,
                "text": text
            })

        full_text = "\n".join(
            page["text"]
            for page in pages
        ).strip()

        return {
            "text": full_text,
            "pages": pages,
            "page_count": len(pages),
            "characters": len(full_text)
        }


ocr_service = OCRService()