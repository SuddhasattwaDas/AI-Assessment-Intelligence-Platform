from typing import Optional, List
from pydantic import BaseModel, Field


class ExtractedQuestion(BaseModel):
    question_number: str

    question_text: Optional[str] = None

    section: Optional[str] = None

    marks: Optional[float] = None

    question_type: str = "unknown"

    has_or_choice: bool = False

    parent_question: Optional[str] = None

    source_pages: List[int] = Field(default_factory=list)

    confidence: float = 0.0

    extraction_method: str = "regex"

    notes: Optional[str] = None


class QuestionExtractionResult(BaseModel):
    assessment_title: Optional[str] = None

    subject: Optional[str] = None

    total_questions: int = 0

    questions: List[ExtractedQuestion] = Field(default_factory=list)

    unmapped_content: List[str] = Field(default_factory=list)