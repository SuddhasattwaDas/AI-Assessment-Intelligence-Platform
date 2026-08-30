import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from app.domain.unified_document import DocumentBlock, BlockType, PageContent


@dataclass
class NormalizationResult:
    pages: List[PageContent]
    removed_blocks: int
    merged_blocks: int
    fixed_line_breaks: int
    metadata: Dict[str, Any]


class TextNormalizer:
    REPEATED_SPACES = re.compile(r"[ \t]+")
    EXCESSIVE_NEWLINES = re.compile(r"\n{3,}")
    BROKEN_WORDS = re.compile(r"(\w+)-\n(\w+)")
    BROKEN_SENTENCES = re.compile(r"([a-z])\n([A-Z])")
    PAGE_NUMBER_PATTERNS = [
        re.compile(r"^\s*\d+\s*$"),
        re.compile(r"^\s*page\s+\d+\s*$", re.IGNORECASE),
        re.compile(r"^\s*\d+\s*/\s*\d+\s*$"),
        re.compile(r"^\s*page\s+\d+\s+of\s+\d+\s*$", re.IGNORECASE),
    ]
    HEADER_FOOTER_PATTERNS = [
        re.compile(r"class\s+\d+.*?(?:examination|board|university)", re.IGNORECASE),
        re.compile(r"(?:maximum|total)\s+marks\s*[:\-]?\s*\d+", re.IGNORECASE),
        re.compile(r"time\s*[:\-]\s*\d+\s*(?:hours?|hrs?|minutes?|mins?)", re.IGNORECASE),
        re.compile(r"subject\s*[:\-]\s*\w+", re.IGNORECASE),
        re.compile(r"paper\s*(?:code|no|number)\s*[:\-]\s*\w+", re.IGNORECASE),
    ]

    def __init__(self):
        self.min_block_length = 3

    def normalize_document(self, pages: List[PageContent]) -> NormalizationResult:
        removed_count = 0
        merged_count = 0
        fixed_breaks = 0

        for page in pages:
            page.blocks = self._remove_noise_blocks(page.blocks)
            page.blocks, merged = self._merge_fragmented_blocks(page.blocks)
            merged_count += merged
            page.blocks, fixed = self._fix_line_breaks(page.blocks)
            fixed_breaks += fixed
            page.text = self._reconstruct_page_text(page.blocks)

        all_blocks = []
        for page in pages:
            all_blocks.extend(page.blocks)
        header_footer_signatures = self._detect_repeated_headers_footers(all_blocks)
        for page in pages:
            page.blocks = self._remove_repeated_headers_footers(page.blocks, header_footer_signatures)

        removed_count = sum(1 for p in pages for b in p.blocks if b.block_type in (BlockType.HEADER, BlockType.FOOTER, BlockType.PAGE_NUMBER))

        return NormalizationResult(
            pages=pages,
            removed_blocks=removed_count,
            merged_blocks=merged_count,
            fixed_line_breaks=fixed_breaks,
            metadata={
                "total_pages": len(pages),
                "total_blocks": sum(len(p.blocks) for p in pages),
            }
        )

    def _remove_noise_blocks(self, blocks: List[DocumentBlock]) -> List[DocumentBlock]:
        filtered = []
        for block in blocks:
            if len(block.text.strip()) < self.min_block_length:
                continue
            if self._is_page_number(block.text):
                block.block_type = BlockType.PAGE_NUMBER
                continue
            if self._is_header_footer_metadata(block.text):
                block.block_type = BlockType.METADATA
                continue
            filtered.append(block)
        return filtered

    def _is_page_number(self, text: str) -> bool:
        return any(p.match(text.strip()) for p in self.PAGE_NUMBER_PATTERNS)

    def _is_header_footer_metadata(self, text: str) -> bool:
        return any(p.search(text) for p in self.HEADER_FOOTER_PATTERNS)

    def _merge_fragmented_blocks(self, blocks: List[DocumentBlock]) -> Tuple[List[DocumentBlock], int]:
        if not blocks:
            return blocks, 0

        merged = []
        current = blocks[0]
        merge_count = 0

        for next_block in blocks[1:]:
            if self._should_merge(current, next_block):
                current.text += " " + next_block.text
                if current.bbox and next_block.bbox:
                    current.bbox = self._union_bbox(current.bbox, next_block.bbox)
                current.metadata["merged_from"] = current.metadata.get("merged_from", []) + [next_block.block_id]
                merge_count += 1
            else:
                merged.append(current)
                current = next_block

        merged.append(current)
        return merged, merge_count

    def _should_merge(self, block1: DocumentBlock, block2: DocumentBlock) -> bool:
        if block1.block_type != block2.block_type:
            return False
        if block1.page_number != block2.page_number:
            return False
        if not block1.bbox or not block2.bbox:
            return False

        vertical_gap = block2.bbox.y0 - block1.bbox.y1
        horizontal_overlap = min(block1.bbox.x1, block2.bbox.x1) - max(block1.bbox.x0, block2.bbox.x0)

        same_column = horizontal_overlap > 0
        close_vertically = 0 <= vertical_gap < 30

        if same_column and close_vertically:
            text1 = block1.text.strip()
            text2 = block2.text.strip()
            if text1 and not text1[-1] in ".!?:":
                return True
            if text1.endswith("-"):
                return True

        return False

    def _union_bbox(self, bbox1: "BoundingBox", bbox2: "BoundingBox") -> "BoundingBox":
        from app.domain.unified_document import BoundingBox
        return BoundingBox(
            x0=min(bbox1.x0, bbox2.x0),
            y0=min(bbox1.y0, bbox2.y0),
            x1=max(bbox1.x1, bbox2.x1),
            y1=max(bbox1.y1, bbox2.y1),
            page_width=bbox1.page_width,
            page_height=bbox1.page_height,
        )

    def _fix_line_breaks(self, blocks: List[DocumentBlock]) -> Tuple[List[DocumentBlock], int]:
        fixed = 0
        for block in blocks:
            original = block.text
            text = self.BROKEN_WORDS.sub(r"\1\2", block.text)
            text = self.BROKEN_SENTENCES.sub(r"\1 \2", text)
            text = self.REPEATED_SPACES.sub(" ", text)
            text = self.EXCESSIVE_NEWLINES.sub("\n\n", text)
            block.text = text.strip()
            if original != block.text:
                fixed += 1
        return blocks, fixed

    def _detect_repeated_headers_footers(self, all_blocks: List[DocumentBlock]) -> Dict[str, int]:
        text_counts = {}
        for block in all_blocks:
            if block.block_type in (BlockType.HEADER, BlockType.FOOTER, BlockType.METADATA):
                normalized = self._normalize_for_comparison(block.text)
                if len(normalized) > 10:
                    text_counts[normalized] = text_counts.get(normalized, 0) + 1
        return {k: v for k, v in text_counts.items() if v >= 2}

    def _normalize_for_comparison(self, text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r"\d+", "#", text)
        text = re.sub(r"[^\w\s]", "", text)
        text = re.sub(r"\s+", " ", text)
        return text

    def _remove_repeated_headers_footers(self, blocks: List[DocumentBlock], signatures: Dict[str, int]) -> List[DocumentBlock]:
        filtered = []
        for block in blocks:
            if block.block_type in (BlockType.HEADER, BlockType.FOOTER, BlockType.METADATA):
                normalized = self._normalize_for_comparison(block.text)
                if normalized in signatures:
                    continue
            filtered.append(block)
        return filtered

    def _reconstruct_page_text(self, blocks: List[DocumentBlock]) -> str:
        return "\n".join(b.text for b in blocks if b.text.strip() and b.block_type not in (BlockType.HEADER, BlockType.FOOTER, BlockType.PAGE_NUMBER))


text_normalizer = TextNormalizer()