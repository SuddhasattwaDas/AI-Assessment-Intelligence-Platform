from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class QuestionType(str, Enum):
    MCQ = "MCQ"
    SHORT_ANSWER = "SHORT_ANSWER"
    LONG_ANSWER = "LONG_ANSWER"
    CASE_BASED = "CASE_BASED"
    DIAGRAM = "DIAGRAM"


class AssessmentStatus(str, Enum):
    UPLOADED = "uploaded"
    NORMALIZED = "normalized"
    OCR_COMPLETED = "ocr_completed"
    EXTRACTED = "extracted"
    MAPPED = "mapped"


class FileInfo(BaseModel):
    filename: str


class CreateAssessmentResponse(BaseModel):
    assessment_id: str
    status: AssessmentStatus

    question_paper: FileInfo
    answer_sheet: FileInfo


class BasicResponse(BaseModel):
    assessment_id: str
    status: AssessmentStatus
    message: str


class OCRData(BaseModel):
    question_paper_characters: int
    answer_sheet_characters: int


class OCRResponse(BaseModel):
    assessment_id: str
    status: AssessmentStatus
    message: str
    data: OCRData


class ExtractedQuestion(BaseModel):
    question_number: int = Field(gt=0)

    question: str = Field(min_length=5)

    type: QuestionType

    options: list[str] = Field(default_factory=list)

    marks: Optional[float] = None


class ExtractResponseData(BaseModel):
    questions: list[ExtractedQuestion]


class ExtractResponse(BaseModel):
    assessment_id: str
    status: AssessmentStatus
    message: str

    data: ExtractResponseData


class ExtractedAnswer(BaseModel):
    question_number: int

    answer: str

    confidence: float = Field(
        default=1.0,
        ge=0,
        le=1
    )


class MappedAnswer(BaseModel):
    question_number: int

    question_type: QuestionType

    student_answer: Optional[str] = None

    correct_answer: Optional[str] = None

    is_correct: Optional[bool] = None

    match_confidence: float = 0.0

    status: str


class MappingDebug(BaseModel):
    questions_found: int

    answers_found: int

    answers_matched: int

    answers_unmatched: int

    unmatched_question_numbers: list[int]


class MapResponseData(BaseModel):
    mapped_answers: list[MappedAnswer]

    debug: MappingDebug


class MapResponse(BaseModel):
    assessment_id: str

    status: AssessmentStatus

    message: str

    data: MapResponseData