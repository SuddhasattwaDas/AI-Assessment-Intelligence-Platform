import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from app.domain.unified_document import (
    UnifiedDocument,
    PageContent,
    DocumentBlock,
    BlockType,
    BoundingBox,
)


@dataclass
class AnswerRegion:
    question_number: int
    page: int
    bbox: Dict[str, float]
    text: str
    confidence: float
    spans_pages: bool = False
    continuation_pages: List[int] = None

    def __post_init__(self):
        if self.continuation_pages is None:
            self.continuation_pages = []


class AnswerExtractionService:
    """
    Extract student answers from handwritten answer sheets with coordinate tracking.
    Supports:
    - Explicit numbering (1., 1), Q1, Ans 1)
    - Out-of-order answers
    - Multi-page answers
    - Answers spanning multiple regions
    """
    
    # Patterns for detecting answer markers
    ANSWER_PATTERNS = [
        # 1. Answer text
        re.compile(r"(?:^|\n)\s*(\d{1,3})[\.\)]\s*", re.IGNORECASE | re.MULTILINE),
        # Q1. Answer text
        re.compile(r"(?:^|\n)\s*Q(?:uestion)?\s*(\d{1,3})[\.\):\-]\s*", re.IGNORECASE | re.MULTILINE),
        # Ans 1: Answer text
        re.compile(r"(?:^|\n)\s*Ans(?:wer)?\.?\s*(\d{1,3})[\.\):\-]\s*", re.IGNORECASE | re.MULTILINE),
        # 1) Answer text (with parenthesis)
        re.compile(r"(?:^|\n)\s*\(\s*(\d{1,3})\s*\)\s*", re.IGNORECASE | re.MULTILINE),
    ]
    
    # Patterns for detecting continuation of previous answer
    CONTINUATION_PATTERNS = [
        re.compile(r"(?:^|\n)\s*(?:cont\.?|continued|...)\s*$", re.IGNORECASE),
    ]
    
    def __init__(self):
        self.min_answer_length = 2
        self.max_answer_length = 5000
    
    def extract_answers_with_regions(self, document: UnifiedDocument) -> List[Dict[str, Any]]:
        """
        Extract all answers from the answer sheet document with coordinate regions.
        Returns list of dicts with question_number, text, regions, confidence.
        """
        if not document or not document.pages:
            return []
        
        all_blocks = []
        for page in document.pages:
            for block in page.blocks:
                if block.text.strip():
                    all_blocks.append(block)
        
        if not all_blocks:
            return []
        
        # Find all answer markers with their positions
        markers = self._find_answer_markers(all_blocks)
        
        if not markers:
            # No markers found - return empty list instead of fake answers
            return []
        
        # Build answer regions from markers
        answer_regions = self._build_answer_regions(markers, all_blocks, document)
        
        # Convert to output format
        results = []
        for region in answer_regions:
            # Convert bbox to x0,y0,x1,y1 format
            bbox = region.bbox
            if "x" in bbox and "width" in bbox:
                x = bbox.get("x", 0)
                y = bbox.get("y", 0)
                w = bbox.get("width", 800)
                h = bbox.get("height", 500)
                bbox = {"x0": x, "y0": y, "x1": x + w, "y1": y + h}
            elif "x0" not in bbox:
                # No valid bbox - skip this region
                continue
            
            # Get page dimensions
            page = document.get_page(region.page)
            page_width = page.width if page else None
            page_height = page.height if page else None
            
            # Main answer region
            main_region = {
                "question_number": str(region.question_number),
                "page": region.page,
                "bbox": bbox,
                "text_preview": region.text[:200],
                "page_width": page_width,
                "page_height": page_height,
            }
            
            # Continuation regions
            continuation_regions = []
            for p in region.continuation_pages:
                cont_bbox = self._estimate_continuation_bbox(document, p)
                if "x" in cont_bbox and "width" in cont_bbox:
                    x = cont_bbox.get("x", 0)
                    y = cont_bbox.get("y", 0)
                    w = cont_bbox.get("width", 800)
                    h = cont_bbox.get("height", 500)
                    cont_bbox = {"x0": x, "y0": y, "x1": x + w, "y1": y + h}
                elif "x0" not in cont_bbox:
                    # Skip invalid continuation bboxes
                    continue
                
                cont_page = document.get_page(p)
                cont_page_width = cont_page.width if cont_page else None
                cont_page_height = cont_page.height if cont_page else None
                
                continuation_regions.append({
                    "question_number": str(region.question_number),
                    "page": p,
                    "bbox": cont_bbox,
                    "text_preview": "(continuation)",
                    "page_width": cont_page_width,
                    "page_height": cont_page_height,
                })
            
            results.append({
                "question_number": str(region.question_number),
                "text": region.text,
                "confidence": region.confidence,
                "answer_regions": [main_region] + continuation_regions,
                "spans_pages": region.spans_pages,
                "source_pages": [region.page] + region.continuation_pages,
            })
        
        return results
    
    def _find_answer_markers(self, blocks: List[DocumentBlock]) -> List[Dict]:
        """Find all answer number markers in the document."""
        markers = []
        
        for block in blocks:
            text = block.text.strip()
            if not text:
                continue
            
            for pattern in self.ANSWER_PATTERNS:
                for match in pattern.finditer(text):
                    q_num = int(match.group(1))
                    if q_num <= 0 or q_num > 200:
                        continue
                    
                    # Calculate position within block
                    start_pos = match.start()
                    end_pos = match.end()
                    
                    markers.append({
                        "question_number": q_num,
                        "block": block,
                        "match_start": start_pos,
                        "match_end": end_pos,
                        "block_text": text,
                        "page": block.page_number,
                        "pattern_type": pattern.pattern[:30],
                    })
                    break  # Only first match per block
        
        # Sort by page then by reading order
        markers.sort(key=lambda m: (m["page"], m["block"].reading_order if m["block"].reading_order else 0))
        return markers
    
    def _build_answer_regions(
        self, 
        markers: List[Dict], 
        all_blocks: List[DocumentBlock],
        document: UnifiedDocument
    ) -> List[AnswerRegion]:
        """Build answer regions from detected markers."""
        if not markers:
            return []
        
        regions = []
        
        for i, marker in enumerate(markers):
            q_num = marker["question_number"]
            start_block = marker["block"]
            start_page = marker["page"]
            
            # Determine end of this answer
            end_idx = len(all_blocks)
            next_page = None
            
            if i + 1 < len(markers):
                next_marker = markers[i + 1]
                # Find the block index of next marker
                for idx, block in enumerate(all_blocks):
                    if block == next_marker["block"]:
                        end_idx = idx
                        break
            
            # Collect blocks for this answer
            answer_blocks = []
            pages = set()
            
            for block in all_blocks:
                block_idx = all_blocks.index(block)
                if block_idx < all_blocks.index(start_block):
                    continue
                if block_idx >= end_idx:
                    break
                if block.page_number == start_page or (block.page_number > start_page and block_idx < end_idx):
                    answer_blocks.append(block)
                    pages.add(block.page_number)
            
            # Extract text after the marker
            full_text = self._extract_answer_text(answer_blocks, marker)
            
            if not full_text or len(full_text.strip()) < self.min_answer_length:
                continue
            
            # Calculate bounding box
            bbox = self._compute_answer_bbox(answer_blocks, start_block, marker)
            
            # Check for multi-page
            pages_list = sorted(pages)
            main_page = pages_list[0] if pages_list else start_page
            continuation = pages_list[1:] if len(pages_list) > 1 else []
            
            confidence = self._calculate_confidence(full_text, len(answer_blocks))
            
            regions.append(AnswerRegion(
                question_number=q_num,
                page=main_page,
                bbox=bbox,
                text=full_text.strip(),
                confidence=confidence,
                spans_pages=len(continuation) > 0,
                continuation_pages=continuation,
            ))
        
        # Handle duplicate question numbers (keep longest)
        regions = self._deduplicate_regions(regions)
        
        return regions
    
    def _extract_answer_text(self, blocks: List[DocumentBlock], marker: Dict) -> str:
        """Extract answer text from blocks, removing the marker."""
        texts = []
        first = True
        
        for block in blocks:
            text = block.text.strip()
            if not text:
                continue
            
            if first and block == marker["block"]:
                # Remove the marker from the first block
                match_text = marker["block_text"][marker["match_start"]:marker["match_end"]]
                text = text.replace(match_text, "", 1).strip()
                first = False
            
            if text:
                texts.append(text)
        
        return "\n".join(texts)
    
    def _compute_answer_bbox(
        self, 
        blocks: List[DocumentBlock], 
        start_block: DocumentBlock,
        marker: Dict
    ) -> Dict[str, float]:
        """Compute bounding box for the answer region in x0,y0,x1,y1 format."""
        valid_bboxes = [b.bbox for b in blocks if b.bbox and b.bbox.x0 is not None]
        
        if not valid_bboxes:
            # No valid bbox - return empty dict to indicate no valid region
            return {}
        
        x0 = min(b.x0 for b in valid_bboxes)
        y0 = min(b.y0 for b in valid_bboxes)
        x1 = max(b.x1 for b in valid_bboxes)
        y1 = max(b.y1 for b in valid_bboxes)
        
        return {
            "x0": x0,
            "y0": y0,
            "x1": x1,
            "y1": y1,
        }
    
    def _calculate_confidence(self, text: str, num_blocks: int) -> float:
        """Calculate confidence based on text quality and structure."""
        confidence = 0.5
        
        if len(text) >= 10:
            confidence += 0.2
        if len(text) >= 50:
            confidence += 0.1
        if num_blocks >= 2:
            confidence += 0.1
        if any(c.isalpha() for c in text) and any(c.isdigit() for c in text):
            confidence += 0.1
        
        return min(confidence, 0.95)
    
    def _deduplicate_regions(self, regions: List[AnswerRegion]) -> List[AnswerRegion]:
        """Remove duplicate question numbers, keeping the most complete answer."""
        seen = {}
        for region in regions:
            q_num = region.question_number
            if q_num not in seen or len(region.text) > len(seen[q_num].text):
                seen[q_num] = region
        return list(seen.values())
    
    def _estimate_continuation_bbox(self, document: UnifiedDocument, page_num: int) -> Dict[str, float]:
        """Estimate bbox for continuation pages."""
        page = document.get_page(page_num)
        if page and page.width and page.height:
            return {
                "x0": 0,
                "y0": 0,
                "x1": page.width,
                "y1": page.height * 0.5,  # Assume top half
            }
        return {}
    
    def _fallback_extract(self, full_text: str, document: UnifiedDocument) -> List[Dict[str, Any]]:
        """Fallback extraction when no markers found - returns empty list instead of fake answers."""
        return []


# Singleton instance
answer_extraction_service = AnswerExtractionService()


def extract_answers_with_regions(document: UnifiedDocument) -> List[Dict[str, Any]]:
    """Standalone function for answer extraction."""
    return answer_extraction_service.extract_answers_with_regions(document)