from typing import List, Optional, Literal

from pydantic import BaseModel, Field


class QuestionAnswer(BaseModel):
    question_number: str = Field(
        ...,
        description="Question identifier, for example Q1, Q2, Q22"
    )

    question_text: Optional[str] = Field(
        default=None,
        description="Question text if available"
    )

    answer_text: Optional[str] = Field(
        default=None,
        description="Student answer mapped to this question"
    )

    answer_type: Literal[
        "mcq",
        "short_answer",
        "long_answer",
        "diagram",
        "mixed",
        "unknown"
    ] = "unknown"

    source_pages: List[int] = Field(default_factory=list)

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0
    )

    mapping_method: str = Field(
        default="hybrid"
    )

    status: Literal[
        "mapped",
        "low_confidence",
        "missing",
        "unmapped"
    ] = "mapped"

    vlm_required: bool = False

    notes: Optional[str] = None


class UnmappedContent(BaseModel):
    content: str

    reason: Optional[str] = None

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


class ExtractionRequest(BaseModel):
    raw_text: str