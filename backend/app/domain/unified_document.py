from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
import uuid
from datetime import datetime


class BlockType(str, Enum):
    TITLE = "title"
    METADATA = "metadata"
    INSTRUCTION = "instruction"
    SECTION = "section"
    QUESTION_CANDIDATE = "question_candidate"
    OPTION_CANDIDATE = "option_candidate"
    TABLE = "table"
    DIAGRAM_REFERENCE = "diagram_reference"
    HEADER = "header"
    FOOTER = "footer"
    PAGE_NUMBER = "page_number"
    UNKNOWN = "unknown"


class DocumentType(str, Enum):
    DIGITAL = "digital"
    SCANNED = "scanned"
    HYBRID = "hybrid"
    COMPLEX_LAYOUT = "complex_layout"


class ExtractionStrategy(str, Enum):
    NATIVE = "native"
    OCR = "ocr"
    HYBRID = "hybrid"


@dataclass
class BoundingBox:
    x0: float
    y0: float
    x1: float
    y1: float
    page_width: float
    page_height: float

    def to_dict(self) -> Dict[str, float]:
        return {
            "x0": self.x0,
            "y0": self.y0,
            "x1": self.x1,
            "y1": self.y1,
            "page_width": self.page_width,
            "page_height": self.page_height,
        }

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0

    @property
    def center_x(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def center_y(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass
class DocumentBlock:
    block_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    block_type: BlockType = BlockType.UNKNOWN
    text: str = ""
    confidence: float = 0.0
    page_number: int = 1
    bbox: Optional[BoundingBox] = None
    source: str = "unknown"
    metadata: Dict[str, Any] = field(default_factory=dict)
    reading_order: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "block_id": self.block_id,
            "block_type": self.block_type.value,
            "text": self.text,
            "confidence": self.confidence,
            "page_number": self.page_number,
            "bbox": self.bbox.to_dict() if self.bbox else None,
            "source": self.source,
            "metadata": self.metadata,
            "reading_order": self.reading_order,
        }


@dataclass
class VisualElement:
    element_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    element_type: str = "unknown"
    page_number: int = 1
    bbox: Optional[BoundingBox] = None
    image_path: Optional[str] = None
    description: Optional[str] = None
    associated_question_ids: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "element_id": self.element_id,
            "element_type": self.element_type,
            "page_number": self.page_number,
            "bbox": self.bbox.to_dict() if self.bbox else None,
            "image_path": self.image_path,
            "description": self.description,
            "associated_question_ids": self.associated_question_ids,
            "metadata": self.metadata,
        }


@dataclass
class PageContent:
    page_number: int
    width: float
    height: float
    text: str = ""
    blocks: List[DocumentBlock] = field(default_factory=list)
    visual_elements: List[VisualElement] = field(default_factory=list)
    image_path: Optional[str] = None
    extraction_method: ExtractionStrategy = ExtractionStrategy.NATIVE
    ocr_confidence: float = 0.0


@dataclass
class UnifiedDocument:
    document_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    original_filename: str = ""
    document_type: DocumentType = DocumentType.DIGITAL
    extraction_strategy: ExtractionStrategy = ExtractionStrategy.NATIVE
    pages: List[PageContent] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    processing_time_ms: float = 0.0

    def get_all_blocks(self) -> List[DocumentBlock]:
        all_blocks = []
        for page in self.pages:
            all_blocks.extend(page.blocks)
        return all_blocks

    def get_all_visual_elements(self) -> List[VisualElement]:
        all_elements = []
        for page in self.pages:
            all_elements.extend(page.visual_elements)
        return all_elements

    def get_page(self, page_number: int) -> Optional[PageContent]:
        for page in self.pages:
            if page.page_number == page_number:
                return page
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "original_filename": self.original_filename,
            "document_type": self.document_type.value,
            "extraction_strategy": self.extraction_strategy.value,
            "pages": [
                {
                    "page_number": p.page_number,
                    "width": p.width,
                    "height": p.height,
                    "text": p.text,
                    "blocks": [b.to_dict() for b in p.blocks],
                    "visual_elements": [v.to_dict() for v in p.visual_elements],
                    "image_path": p.image_path,
                    "extraction_method": p.extraction_method.value,
                    "ocr_confidence": p.ocr_confidence,
                }
                for p in self.pages
            ],
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "processing_time_ms": self.processing_time_ms,
        }


@dataclass
class DocumentClassificationResult:
    document_type: DocumentType
    extraction_strategy: ExtractionStrategy
    confidence: float
    native_text_coverage: float
    native_text_quality: float
    page_count: int
    sampled_pages: int
    reasoning: str