from dataclasses import dataclass, field
from typing import Optional


@dataclass
class OCRTextBlock:
    """
    Represents a block of text detected
    on a page along with its position.
    """

    text: str

    confidence: float

    x: int
    y: int

    width: int
    height: int


@dataclass
class OCRResult:
    """
    Complete OCR result for one page.
    """

    page_number: int

    image_path: str

    text: str

    confidence: float

    blocks: list[OCRTextBlock] = field(
        default_factory=list
    )