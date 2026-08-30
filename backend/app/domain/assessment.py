from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class UploadedDocument:
    filename: str
    content: bytes
    content_type: Optional[str] = None

    normalized_content: Optional[bytes] = None
    ocr_text: Optional[str] = None


@dataclass
class Assessment:
    assessment_id: str
    question_paper: UploadedDocument
    answer_sheet: UploadedDocument

    status: str = "uploaded"

    extracted_questions: List[dict] = field(default_factory=list)
    extracted_answers: List[dict] = field(default_factory=list)
    mapped_results: List[dict] = field(default_factory=list)