from typing import Optional, List
from pydantic import BaseModel, Field


class Option(BaseModel):
    label: str
    text: str


class DiagramReference(BaseModel):
    page_number: Optional[int] = None
    description: Optional[str] = None
    image_path: Optional[str] = None


class Question(BaseModel):
    question_number: int

    section: Optional[str] = None

    question_type: str = Field(
        description="mcq, short_answer, long_answer, case_based, diagram_based"
    )

    question_text: str

    options: List[Option] = Field(default_factory=list)

    marks: Optional[float] = None

    has_diagram: bool = False

    diagram_reference: Optional[DiagramReference] = None

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0
    )


class ExtractionResult(BaseModel):
    assessment_id: str

    total_questions: int

    questions: List[Question]