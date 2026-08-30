from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DocumentPage:
    page_number: int

    original_page_number: Optional[int] = None

    width: Optional[float] = None

    height: Optional[float] = None

    image_path: Optional[str] = None

    normalized_image_path: Optional[str] = None


@dataclass
class Document:
    filename: str

    pages: List[DocumentPage] = field(
        default_factory=list
    )

    original_path: Optional[str] = None

    normalized: bool = False

    total_pages: int = 0

    def update_total_pages(self):
        self.total_pages = len(self.pages)