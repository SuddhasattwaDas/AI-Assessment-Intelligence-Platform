from typing import List, Optional

from pydantic import BaseModel, Field


class RubricCriterion(BaseModel):
    criterion: str
    marks: float
    description: Optional[str] = None


class QuestionForGrading(BaseModel):
    question_number: int
    question: str
    maximum_marks: float

    reference_answer: Optional[str] = None

    rubric: List[RubricCriterion] = Field(
        default_factory=list
    )


class StudentAnswer(BaseModel):
    question_number: int

    answer: Optional[str] = None

    extraction_confidence: float = 1.0


class GradingResult(BaseModel):
    question_number: int

    awarded_marks: float
    maximum_marks: float
    percentage: float

    correctness: str

    strengths: List[str] = Field(
        default_factory=list
    )

    missing_points: List[str] = Field(
        default_factory=list
    )

    incorrect_points: List[str] = Field(
        default_factory=list
    )

    feedback: str = ""

    reasoning: str = ""

    confidence: float = 0.0

    review_required: bool = False