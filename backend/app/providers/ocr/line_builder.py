from collections import defaultdict

from app.domain.document import (
    BoundingBox,
    DocumentElement,
)
from app.domain.enums import (
    ElementType,
    ExtractionSource,
)


class OCRLineBuilder:
    """
    Groups OCR word elements into lines.

    Tesseract gives us:
        word → coordinates

    We reconstruct:
        line → combined text + combined bbox
    """

    def build_lines(
        self,
        words: list[DocumentElement],
    ) -> list[DocumentElement]:

        grouped = defaultdict(list)

        for word in words:

            metadata = word.metadata

            key = (
                metadata.get("page_number"),
                metadata.get("block_num"),
                metadata.get("par_num"),
                metadata.get("line_num"),
            )

            grouped[key].append(word)

        lines = []

        for line_index, (
            key,
            line_words,
        ) in enumerate(grouped.items()):

            line_words.sort(
                key=lambda item: item.bbox.x
            )

            text = " ".join(
                word.content
                for word in line_words
                if word.content
            )

            if not text:
                continue

            min_x = min(
                word.bbox.x
                for word in line_words
            )

            min_y = min(
                word.bbox.y
                for word in line_words
            )

            max_x = max(
                word.bbox.x2
                for word in line_words
            )

            max_y = max(
                word.bbox.y2
                for word in line_words
            )

            confidences = [
                word.confidence
                for word in line_words
                if word.confidence is not None
            ]

            average_confidence = (
                sum(confidences)
                / len(confidences)
                if confidences
                else None
            )

            page_number = key[0]

            lines.append(
                DocumentElement(
                    id=(
                        f"ocr_line_"
                        f"{page_number}_"
                        f"{line_index}"
                    ),

                    element_type=(
                        ElementType.TEXT
                    ),

                    bbox=BoundingBox(
                        x=min_x,
                        y=min_y,
                        width=max_x - min_x,
                        height=max_y - min_y,
                    ),

                    source=(
                        ExtractionSource.OCR
                    ),

                    content=text,

                    confidence=(
                        average_confidence
                    ),

                    metadata={
                        "page_number": (
                            page_number
                        ),

                        "word_count": (
                            len(line_words)
                        ),

                        "source_word_ids": [
                            word.id
                            for word in line_words
                        ],
                    },
                )
            )

        lines.sort(
            key=lambda item: (
                item.metadata.get(
                    "page_number",
                    0,
                ),
                item.bbox.y,
                item.bbox.x,
            )
        )

        return lines


ocr_line_builder = OCRLineBuilder()