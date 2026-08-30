import fitz
from pathlib import Path
from typing import List, Tuple
import time

from app.domain.unified_document import (
    DocumentClassificationResult,
    DocumentType,
    ExtractionStrategy,
)
from app.core.config import settings


class DocumentClassifier:
    MIN_TEXT_LENGTH = 50
    MIN_TEXT_COVERAGE = 0.3
    QUALITY_THRESHOLD = 0.6
    SAMPLE_PAGES = 3

    def __init__(self):
        self.min_text_length = self.MIN_TEXT_LENGTH
        self.min_text_coverage = self.MIN_TEXT_COVERAGE
        self.quality_threshold = self.QUALITY_THRESHOLD

    def classify(self, pdf_path: str) -> DocumentClassificationResult:
        start_time = time.time()
        doc = fitz.open(pdf_path)
        page_count = len(doc)

        sample_size = min(self.SAMPLE_PAGES, page_count)
        sampled_pages = []

        total_native_chars = 0
        total_page_area = 0
        pages_with_text = 0

        for i in range(sample_size):
            page = doc[i]
            text = page.get_text("text").strip()
            char_count = len(text)

            page_area = page.rect.width * page.rect.height
            total_page_area += page_area
            total_native_chars += char_count

            if char_count >= self.min_text_length:
                pages_with_text += 1

            sampled_pages.append({
                "page": i + 1,
                "char_count": char_count,
                "has_text": char_count >= self.min_text_length,
            })

        doc.close()

        native_text_coverage = pages_with_text / sample_size if sample_size > 0 else 0
        avg_chars_per_page = total_native_chars / sample_size if sample_size > 0 else 0
        native_text_quality = min(avg_chars_per_page / 500, 1.0)

        if native_text_coverage >= 0.8 and native_text_quality >= self.quality_threshold:
            doc_type = DocumentType.DIGITAL
            strategy = ExtractionStrategy.NATIVE
            confidence = 0.95
            reasoning = "High native text coverage and quality - using native extraction"
        elif native_text_coverage >= 0.3 and native_text_quality >= 0.3:
            doc_type = DocumentType.HYBRID
            strategy = ExtractionStrategy.HYBRID
            confidence = 0.8
            reasoning = "Partial native text - using hybrid extraction (native + OCR for weak pages)"
        elif native_text_coverage > 0:
            doc_type = DocumentType.HYBRID
            strategy = ExtractionStrategy.HYBRID
            confidence = 0.7
            reasoning = "Low native text coverage - hybrid with OCR fallback"
        else:
            doc_type = DocumentType.SCANNED
            strategy = ExtractionStrategy.OCR
            confidence = 0.9
            reasoning = "No usable native text - full OCR required"

        processing_time = (time.time() - start_time) * 1000

        return DocumentClassificationResult(
            document_type=doc_type,
            extraction_strategy=strategy,
            confidence=confidence,
            native_text_coverage=native_text_coverage,
            native_text_quality=native_text_quality,
            page_count=page_count,
            sampled_pages=sample_size,
            reasoning=reasoning,
        )

    def should_use_ocr_for_page(self, page: fitz.Page) -> bool:
        text = page.get_text("text").strip()
        return len(text) < self.min_text_length

    def get_page_text_quality(self, page: fitz.Page) -> float:
        text = page.get_text("text").strip()
        char_count = len(text)
        page_area = page.rect.width * page.rect.height
        text_density = char_count / max(page_area / 10000, 1)
        return min(text_density / 50, 1.0)


document_classifier = DocumentClassifier()