"""
Public API Response Schemas - Veda AI Assessment API
Strongly typed contracts for all public endpoints.
"""
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


# =============================================================================
# ENUMS
# =============================================================================

class JobStatus(str, Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    CLASSIFYING = "classifying"
    NORMALIZING = "normalizing"
    EXTRACTING = "extracting"
    VALIDATING = "validating"
    VISUAL_ANALYSIS = "visual_analysis"
    ANSWERING = "answering"
    GRADING = "grading"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"
    REVIEW_REQUIRED = "review_required"


class QuestionType(str, Enum):
    MCQ = "MCQ"
    MULTIPLE_SELECT = "MULTIPLE_SELECT"
    TRUE_FALSE = "TRUE_FALSE"
    ASSERTION_REASON = "ASSERTION_REASON"
    SHORT_ANSWER = "SHORT_ANSWER"
    LONG_ANSWER = "LONG_ANSWER"
    CASE_BASED = "CASE_BASED"
    DIAGRAM_BASED = "DIAGRAM_BASED"
    NUMERICAL = "NUMERICAL"
    FILL_IN_BLANK = "FILL_IN_BLANK"
    MATCH_FOLLOWING = "MATCH_FOLLOWING"
    SUB_QUESTION = "SUB_QUESTION"
    INTERNAL_CHOICE = "INTERNAL_CHOICE"
    UNKNOWN = "UNKNOWN"


class MappingStatus(str, Enum):
    ANSWER_MAPPED = "ANSWER_MAPPED"
    ANSWER_NOT_FOUND = "ANSWER_NOT_FOUND"
    ANSWER_UNMATCHED = "ANSWER_UNMATCHED"
    ANSWER_MULTI_PAGE = "ANSWER_MULTI_PAGE"


class GradingGrade(str, Enum):
    A_PLUS = "A+"
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


# =============================================================================
# BASE MODELS
# =============================================================================

class BoundingBox(BaseModel):
    """Normalized bounding box for visual highlighting."""
    x0: float = Field(..., ge=0, description="Left coordinate")
    y0: float = Field(..., ge=0, description="Top coordinate")
    x1: float = Field(..., ge=0, description="Right coordinate")
    y1: float = Field(..., ge=0, description="Bottom coordinate")
    page_width: Optional[float] = None
    page_height: Optional[float] = None
    
    @property
    def width(self) -> float:
        return self.x1 - self.x0
    
    @property
    def height(self) -> float:
        return self.y1 - self.y0


class ProcessingStage(BaseModel):
    """Individual pipeline stage result."""
    stage: str
    status: Literal["running", "completed", "failed"]
    duration_ms: float
    output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# =============================================================================
# QUESTION MODELS
# =============================================================================

class QuestionOption(BaseModel):
    label: str = Field(..., pattern=r"^[A-D]$")
    text: str
    is_correct: Optional[bool] = None
    confidence: float = Field(default=0.0, ge=0, le=1)


class SubQuestion(BaseModel):
    question_number: str
    question_text: str
    question_type: QuestionType
    marks: Optional[float] = None
    options: List[QuestionOption] = []
    confidence: float = Field(default=0.0, ge=0, le=1)


class AlternativeQuestion(BaseModel):
    question_number: str
    question_text: str
    question_type: QuestionType
    marks: Optional[float] = None
    options: List[QuestionOption] = []
    condition: str = "OR"
    confidence: float = Field(default=0.0, ge=0, le=1)


class Question(BaseModel):
    """Complete question with all hierarchical parts."""
    question_id: str
    question_number: str
    display_number: str
    question_text: str
    question_type: QuestionType
    marks: Optional[float] = None
    section: Optional[str] = None
    section_order: int = 0
    
    options: List[QuestionOption] = []
    sub_questions: List[SubQuestion] = []
    alternatives: List[AlternativeQuestion] = []
    
    confidence: float = Field(default=0.0, ge=0, le=1)
    boundary_confidence: float = Field(default=0.0, ge=0, le=1)
    structural_confidence: float = Field(default=0.0, ge=0, le=1)
    confidence_level: Literal["high", "medium", "low", "review"]
    
    source_pages: List[int] = []
    bbox: Optional[BoundingBox] = None
    
    visual_references: List[Dict[str, Any]] = []


# =============================================================================
# ANSWER MODELS
# =============================================================================

class AnswerRegion(BaseModel):
    """Visual region for answer highlighting on frontend."""
    question_number: str
    page: int
    bbox: Optional[BoundingBox] = None
    text_preview: str


class ExtractedAnswer(BaseModel):
    """Student answer extracted from answer sheet."""
    question_number: str
    text: str
    confidence: float = Field(default=0.0, ge=0, le=1)
    answer_regions: List[AnswerRegion] = []
    source_pages: List[int] = []
    spans_pages: bool = False
    engine: Optional[str] = None  # "htr", "block", "htr+block"


class GeneratedAnswer(BaseModel):
    """AI-generated reference answer for teacher reference."""
    question_id: str
    question_number: str
    answer_content: str
    answer_format: str
    confidence: float = Field(default=0.0, ge=0, le=1)
    marks_allocated: float
    key_points: List[str] = []
    requires_diagram: bool = False
    diagram_description: Optional[str] = None


# =============================================================================
# MAPPING MODELS
# =============================================================================

class Mapping(BaseModel):
    """Question-Answer mapping with visual regions."""
    question_number: str
    question_text: str
    question_type: QuestionType
    marks: Optional[float] = None
    
    student_answer: Optional[str] = None
    answer_found: bool = False
    confidence: float = Field(default=0.0, ge=0, le=1)
    status: MappingStatus
    
    answer_regions: List[AnswerRegion] = []
    source_pages: List[int] = []
    spans_pages: bool = False


class MappingSummary(BaseModel):
    """Summary statistics for mappings."""
    total_questions: int
    answered: int
    unanswered: int
    unmatched_answers: int
    multi_page_answers: int
    unanswered_questions: List[str]
    unmatched_question_numbers: List[str]


# =============================================================================
# GRADING MODELS
# =============================================================================

class GradedQuestion(BaseModel):
    """Single graded question result."""
    question_number: str
    question_text: str
    question_type: QuestionType
    marks: Optional[float] = None
    student_answer: str
    expected_answer: Optional[str] = None
    is_correct: Optional[bool] = None
    score: float
    max_score: float
    percentage: float
    feedback: str
    key_concepts: List[str] = []
    confidence: float = Field(default=0.0, ge=0, le=1)


class GradingSummary(BaseModel):
    """Overall grading summary."""
    overall_percentage: float
    grade: GradingGrade
    correct_count: int
    partially_correct_count: int
    incorrect_count: int
    total_questions: int
    by_question_type: Dict[str, Dict[str, Any]]
    strengths: List[str]
    areas_for_improvement: List[str]


class GradingResult(BaseModel):
    """Complete grading result for an assessment."""
    assessment_id: str
    total_questions: int
    total_score: float
    max_score: float
    percentage: float
    graded_questions: List[GradedQuestion]
    summary: GradingSummary


# =============================================================================
# ASSESSMENT MODELS
# =============================================================================

class AssessmentStructure(BaseModel):
    """Complete extracted question paper structure."""
    assessment_id: str
    title: Optional[str] = None
    subject: Optional[str] = None
    instructions: List[str] = []
    sections: List[Dict[str, Any]] = []
    questions: List[Question] = []
    
    total_questions: int = 0
    total_marks: float = 0.0
    avg_confidence: float = Field(default=0.0, ge=0, le=1)
    low_confidence_count: int = 0
    review_required_count: int = 0


class AssessmentBase(BaseModel):
    """Base assessment fields."""
    assessment_id: str
    title: Optional[str] = None
    subject: Optional[str] = None
    status: JobStatus
    progress: float = Field(default=0.0, ge=0, le=100)
    current_stage: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class AssessmentCreateRequest(BaseModel):
    """Request to create new assessment."""
    title: Optional[str] = None
    subject: Optional[str] = None


class ProcessAssessmentRequest(BaseModel):
    """Request to start assessment processing."""
    auto_grade: bool = False


class AssessmentCreateResponse(AssessmentBase):
    """Response after creating assessment."""
    pass


class AssessmentDetailResponse(AssessmentBase):
    """Full assessment with all results."""
    structure: Optional[AssessmentStructure] = None
    questions: List[Question] = []
    answers: List[ExtractedAnswer] = []
    mappings: List[Mapping] = []
    grading_result: Optional[GradingResult] = None
    visual_regions: List[AnswerRegion] = []
    confidence_summary: Optional[Dict[str, Any]] = None
    consistency_check: Optional[Dict[str, Any]] = None
    processing_stages: List[ProcessingStage] = []


class AssessmentStatusResponse(BaseModel):
    """Processing status response."""
    assessment_id: str
    job_id: str
    status: JobStatus
    progress: float = Field(default=0.0, ge=0, le=100)
    current_stage: Optional[str] = None
    error_message: Optional[str] = None


class AssessmentListResponse(BaseModel):
    """List of assessments with pagination."""
    total: int
    assessments: List[AssessmentBase]


# =============================================================================
# JOB MODELS
# =============================================================================

class JobListResponse(BaseModel):
    total: int
    jobs: List[AssessmentBase]


class JobStatsResponse(BaseModel):
    total_jobs: int
    by_status: Dict[str, int]
    running_jobs: int
    max_concurrent: int


# =============================================================================
# HEALTH
# =============================================================================

class HealthResponse(BaseModel):
    status: Literal["healthy"]
    service: str
    version: str


# =============================================================================
# ERROR RESPONSE
# =============================================================================

class ErrorResponse(BaseModel):
    detail: str
    path: Optional[str] = None


# =============================================================================
# EXPORTS
# =============================================================================

__all__ = [
    # Enums
    "JobStatus",
    "QuestionType",
    "MappingStatus",
    "GradingGrade",
    # Base
    "BoundingBox",
    "ProcessingStage",
    # Questions
    "QuestionOption",
    "SubQuestion",
    "AlternativeQuestion",
    "Question",
    # Answers
    "AnswerRegion",
    "ExtractedAnswer",
    "GeneratedAnswer",
    # Mappings
    "Mapping",
    "MappingSummary",
    # Grading
    "GradedQuestion",
    "GradingSummary",
    "GradingResult",
    # Assessments
    "AssessmentStructure",
    "AssessmentBase",
    "AssessmentCreateRequest",
    "AssessmentCreateResponse",
    "AssessmentDetailResponse",
    "AssessmentStatusResponse",
    "AssessmentListResponse",
    # Jobs
    "JobListResponse",
    "JobStatsResponse",
    # Health/Error
    "HealthResponse",
    "ErrorResponse",
]