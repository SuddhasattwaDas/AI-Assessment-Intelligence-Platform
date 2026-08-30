from typing import List, Optional
from pydantic import BaseModel, Field


# ============================================================
# REQUEST SCHEMAS
# ============================================================

class ExtractionRequest(BaseModel):
    raw_text: str = Field(
        ...,
        min_length=1,
        description="OCR extracted text from a student answer sheet or question paper"
    )


# ============================================================
# STUDENT ANSWER MAPPING
# Existing functionality
# ============================================================

class QuestionAnswer(BaseModel):
    question_number: str
    question_text: Optional[str] = None
    answer_text: Optional[str] = None

    answer_type: str = "unknown"

    source_pages: List[int] = Field(default_factory=list)

    confidence: float = 0.0
    mapping_method: str = "hybrid"

    status: str = "mapped"

    vlm_required: bool = False

    notes: Optional[str] = None


class UnmappedContent(BaseModel):
    content: str
    reason: str
    source_pages: List[int] = Field(default_factory=list)


class AssessmentStructure(BaseModel):
    assessment_title: Optional[str] = None
    subject: Optional[str] = None

    total_questions: int = 0

    mapped_questions: List[QuestionAnswer] = Field(
        default_factory=list
    )

    unmapped_content: List[UnmappedContent] = Field(
        default_factory=list
    )

    mapped_count: int = 0
    missing_count: int = 0
    low_confidence_count: int = 0


# ============================================================
# QUESTION PAPER EXTRACTION
# NEW FUNCTIONALITY
# ============================================================

class QuestionOption(BaseModel):
    label: str
    text: str


class ExtractedQuestion(BaseModel):
    question_number: str

    question_text: str

    section: Optional[str] = None

    marks: Optional[float] = None

    question_type: str = "unknown"

    options: List[QuestionOption] = Field(
        default_factory=list
    )

    confidence: float = 0.0

    extraction_method: str = "regex"

    status: str = "extracted"

    notes: Optional[str] = None


class QuestionExtractionResponse(BaseModel):
    assessment_title: Optional[str] = None

    subject: Optional[str] = None

    total_questions: int = 0

    questions: List[ExtractedQuestion] = Field(
        default_factory=list
    )

    unparsed_content: List[UnmappedContent] = Field(
        default_factory=list
    )

    extracted_count: int = 0

    low_confidence_count: int = 0