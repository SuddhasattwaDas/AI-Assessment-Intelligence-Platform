import fitz
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from app.domain.unified_document import (
    UnifiedDocument,
    PageContent,
    DocumentBlock,
    BlockType,
    VisualElement,
    BoundingBox,
    ExtractionStrategy,
)
from app.domain.hierarchical_question import QuestionType
from app.core.config import settings


@dataclass
class TextSpan:
    text: str
    bbox: BoundingBox
    font_size: float
    font_name: str
    flags: int
    color: int


class LayoutAnalyzer:
    HEADER_FOOTER_MARGIN_RATIO = 0.1
    MIN_BLOCK_HEIGHT = 10
    MIN_BLOCK_WIDTH = 20

    def __init__(self):
        self.header_footer_margin = self.HEADER_FOOTER_MARGIN_RATIO

    def analyze_page(self, page: fitz.Page, page_number: int, image_path: str) -> PageContent:
        width = page.rect.width
        height = page.rect.height

        blocks = self._extract_text_blocks(page, page_number, width, height)
        visual_elements = self._extract_visual_elements(page, page_number, width, height, image_path)
        full_text = self._reconstruct_page_text(blocks)

        header_footer_bounds = self._detect_header_footer_zones(page, width, height)
        blocks = self._classify_header_footer(blocks, header_footer_bounds, height)

        return PageContent(
            page_number=page_number,
            width=width,
            height=height,
            text=full_text,
            blocks=blocks,
            visual_elements=visual_elements,
            image_path=image_path,
            extraction_method=ExtractionStrategy.NATIVE,
            ocr_confidence=1.0,
        )

    def _extract_text_blocks(self, page: fitz.Page, page_number: int, width: float, height: float) -> List[DocumentBlock]:
        blocks = []
        dict_data = page.get_text("dict")
        reading_order = 0

        for block_dict in dict_data.get("blocks", []):
            if block_dict["type"] != 0:
                continue

            block_text = ""
            spans = []
            min_x, min_y = float('inf'), float('inf')
            max_x, max_y = 0, 0

            for line in block_dict.get("lines", []):
                for span in line.get("spans", []):
                    span_text = span["text"].strip()
                    if not span_text:
                        continue
                    block_text += span_text + " "
                    spans.append(TextSpan(
                        text=span_text,
                        bbox=BoundingBox(
                            x0=span["bbox"][0], y0=span["bbox"][1],
                            x1=span["bbox"][2], y1=span["bbox"][3],
                            page_width=width, page_height=height
                        ),
                        font_size=span["size"],
                        font_name=span["font"],
                        flags=span["flags"],
                        color=span["color"],
                    ))
                    min_x = min(min_x, span["bbox"][0])
                    min_y = min(min_y, span["bbox"][1])
                    max_x = max(max_x, span["bbox"][2])
                    max_y = max(max_y, span["bbox"][3])

            block_text = block_text.strip()
            if not block_text or (max_x - min_x) < self.MIN_BLOCK_WIDTH or (max_y - min_y) < self.MIN_BLOCK_HEIGHT:
                continue

            bbox = BoundingBox(
                x0=min_x, y0=min_y, x1=max_x, y1=max_y,
                page_width=width, page_height=height
            )

            block_type = self._classify_block_type(block_text, spans, bbox, height)

            blocks.append(DocumentBlock(
                block_type=block_type,
                text=block_text,
                confidence=1.0,
                page_number=page_number,
                bbox=bbox,
                source="native",
                reading_order=reading_order,
                metadata={
                    "font_sizes": [s.font_size for s in spans],
                    "font_names": list(set(s.font_name for s in spans)),
                    "is_bold": any(s.flags & 16 for s in spans),
                    "span_count": len(spans),
                }
            ))
            reading_order += 1

        blocks.sort(key=lambda b: (b.bbox.y0, b.bbox.x0) if b.bbox else (0, 0))
        for i, block in enumerate(blocks):
            block.reading_order = i

        return blocks

    def _classify_block_type(self, text: str, spans: List[TextSpan], bbox: BoundingBox, page_height: float) -> BlockType:
        lower_text = text.lower().strip()

        if self._is_page_number(lower_text):
            return BlockType.PAGE_NUMBER

        if self._is_header_footer_position(bbox, page_height):
            if self._looks_like_header(lower_text):
                return BlockType.HEADER
            if self._looks_like_footer(lower_text):
                return BlockType.FOOTER

        if self._is_section_heading(lower_text, spans):
            return BlockType.SECTION

        if self._is_instruction(lower_text):
            return BlockType.INSTRUCTION

        if self._is_question_candidate(lower_text):
            return BlockType.QUESTION_CANDIDATE

        if self._is_option_candidate(lower_text):
            return BlockType.OPTION_CANDIDATE

        if self._is_metadata(lower_text):
            return BlockType.METADATA

        if self._is_title(lower_text, spans):
            return BlockType.TITLE

        return BlockType.UNKNOWN

    def _is_page_number(self, text: str) -> bool:
        patterns = [
            r"^\s*\d+\s*$",
            r"^\s*page\s+\d+\s*$",
            r"^\s*\d+\s*/\s*\d+\s*$",
            r"^\s*page\s+\d+\s+of\s+\d+\s*$",
        ]
        return any(re.match(p, text, re.IGNORECASE) for p in patterns)

    def _is_header_footer_position(self, bbox: BoundingBox, page_height: float) -> bool:
        margin = page_height * self.header_footer_margin
        return bbox.y0 < margin or bbox.y1 > (page_height - margin)

    def _looks_like_header(self, text: str) -> bool:
        header_keywords = ["examination", "board", "university", "class", "subject", "paper", "time", "marks"]
        return any(kw in text for kw in header_keywords) and len(text) < 100

    def _looks_like_footer(self, text: str) -> bool:
        footer_keywords = ["page", "roll", "code", "set", "series"]
        return any(kw in text for kw in footer_keywords) and len(text) < 100

    def _is_section_heading(self, text: str, spans: List[TextSpan]) -> bool:
        section_patterns = [
            r"^\s*section\s+[A-Z0-9]+",
            r"^\s*part\s+[A-Z0-9]+",
            r"^\s*[A-Z]\.\s+",
        ]
        if any(re.match(p, text, re.IGNORECASE) for p in section_patterns):
            return True
        avg_font = sum(s.font_size for s in spans) / len(spans) if spans else 0
        is_bold = any(s.flags & 16 for s in spans)
        return is_bold and avg_font > 14 and len(text) < 80

    def _is_instruction(self, text: str) -> bool:
        instruction_keywords = ["instruction", "direction", "note:", "read carefully", "answer all", "attempt"]
        return any(kw in text.lower() for kw in instruction_keywords) and len(text) < 200

    def _is_question_candidate(self, text: str) -> bool:
        patterns = [
            r"^\s*[Qq](?:uestion)?\s*\d+",
            r"^\s*\d+[\.\)]\s",
            r"^\s*\(\s*[a-z]\)",
            r"^\s*\(\s*\d+\s*\)",
        ]
        return any(re.match(p, text) for p in patterns)

    def _is_option_candidate(self, text: str) -> bool:
        patterns = [
            r"^\s*[\(\[]?[A-Da-d][\)\]\.:]\s",
            r"^\s*[\(\[]?[1-4][\)\]\.:]\s",
        ]
        return any(re.match(p, text) for p in patterns)

    def _is_metadata(self, text: str) -> bool:
        meta_patterns = [
            r"maximum\s+marks",
            r"total\s+marks",
            r"time\s*[:\-]",
            r"duration\s*[:\-]",
            r"roll\s*(?:no|number)",
            r"class\s*\d+",
        ]
        return any(re.search(p, text, re.IGNORECASE) for p in meta_patterns)

    def _is_title(self, text: str, spans: List[TextSpan]) -> bool:
        avg_font = sum(s.font_size for s in spans) / len(spans) if spans else 0
        is_bold = any(s.flags & 16 for s in spans)
        return is_bold and avg_font > 16 and len(text) < 120

    def _extract_visual_elements(self, page: fitz.Page, page_number: int, width: float, height: float, image_path: str) -> List[VisualElement]:
        elements = []

        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            try:
                pix = fitz.Pixmap(page.parent, xref)
                if pix.width > 50 and pix.height > 50:
                    elements.append(VisualElement(
                        element_type="image",
                        page_number=page_number,
                        bbox=BoundingBox(0, 0, width, height, width, height),
                        image_path=image_path,
                        metadata={"xref": xref, "width": pix.width, "height": pix.height}
                    ))
            except Exception:
                pass

        drawings = page.get_drawings()
        if drawings:
            diagram_bbox = self._compute_diagram_bbox(drawings, width, height)
            if diagram_bbox:
                elements.append(VisualElement(
                    element_type="diagram",
                    page_number=page_number,
                    bbox=diagram_bbox,
                    image_path=image_path,
                    description="Vector diagram detected",
                    metadata={"drawing_count": len(drawings)}
                ))

        return elements

    def _compute_diagram_bbox(self, drawings: List[Dict], width: float, height: float) -> Optional[BoundingBox]:
        if not drawings:
            return None
        min_x = min(d["rect"].x0 for d in drawings if "rect" in d)
        min_y = min(d["rect"].y0 for d in drawings if "rect" in d)
        max_x = max(d["rect"].x1 for d in drawings if "rect" in d)
        max_y = max(d["rect"].y1 for d in drawings if "rect" in d)
        return BoundingBox(min_x, min_y, max_x, max_y, width, height)

    def _reconstruct_page_text(self, blocks: List[DocumentBlock]) -> str:
        return "\n".join(b.text for b in blocks if b.text.strip())

    def _detect_header_footer_zones(self, page: fitz.Page, width: float, height: float) -> Tuple[float, float]:
        top_margin = height * self.header_footer_margin
        bottom_margin = height * (1 - self.header_footer_margin)
        return (top_margin, bottom_margin)

    def _classify_header_footer(self, blocks: List[DocumentBlock], bounds: Tuple[float, float], page_height: float) -> List[DocumentBlock]:
        top_margin, bottom_margin = bounds
        for block in blocks:
            if block.block_type in (BlockType.HEADER, BlockType.FOOTER, BlockType.PAGE_NUMBER):
                continue
            if block.bbox:
                if block.bbox.y1 <= top_margin:
                    block.block_type = BlockType.HEADER
                elif block.bbox.y0 >= bottom_margin:
                    block.block_type = BlockType.FOOTER
        return blocks


layout_analyzer = LayoutAnalyzer()