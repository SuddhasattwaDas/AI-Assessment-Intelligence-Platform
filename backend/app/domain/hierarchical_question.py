from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
import uuid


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
    
    # Aliases for common LLM responses
    SINGLE_CHOICE = "MCQ"
    MULTIPLE_CHOICE = "MCQ"
    SINGLE_BEST_ANSWER = "MCQ"


class QuestionStatus(str, Enum):
    EXTRACTED = "extracted"
    VALIDATED = "validated"
    REPAIRED = "repaired"
    REVIEW_REQUIRED = "review_required"
    REJECTED = "rejected"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    REVIEW = "review"


@dataclass
class QuestionOption:
    option_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    label: str = ""
    text: str = ""
    is_correct: Optional[bool] = None
    confidence: float = 0.0
    bbox: Optional[Dict[str, float]] = None


@dataclass
class SubQuestion:
    sub_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    question_number: str = ""
    question_text: str = ""
    question_type: QuestionType = QuestionType.UNKNOWN
    marks: Optional[float] = None
    options: List[QuestionOption] = field(default_factory=list)
    confidence: float = 0.0
    source_pages: List[int] = field(default_factory=list)
    bbox: Optional[Dict[str, float]] = None
    parent_question_id: str = ""


@dataclass
class AlternativeQuestion:
    alt_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    question_number: str = ""
    question_text: str = ""
    question_type: QuestionType = QuestionType.UNKNOWN
    marks: Optional[float] = None
    options: List[QuestionOption] = field(default_factory=list)
    condition: str = "OR"
    confidence: float = 0.0
    source_pages: List[int] = field(default_factory=list)
    bbox: Optional[Dict[str, float]] = None


@dataclass
class SharedContext:
    context_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    text: str = ""
    context_type: str = "passage"
    source_pages: List[int] = field(default_factory=list)
    bbox: Optional[Dict[str, float]] = None
    associated_question_ids: List[str] = field(default_factory=list)


@dataclass
class VisualReference:
    element_id: str
    element_type: str
    description: str
    page_number: int
    bbox: Optional[Dict[str, float]] = None
    image_path: Optional[str] = None


@dataclass
class HierarchicalQuestion:
    question_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    question_number: str = ""
    display_number: str = ""
    question_text: str = ""
    question_type: QuestionType = QuestionType.UNKNOWN
    marks: Optional[float] = None
    section: Optional[str] = None
    section_order: int = 0

    options: List[QuestionOption] = field(default_factory=list)
    sub_questions: List[SubQuestion] = field(default_factory=list)
    alternatives: List[AlternativeQuestion] = field(default_factory=list)
    shared_context_id: Optional[str] = None
    visual_references: List[VisualReference] = field(default_factory=list)

    confidence: float = 0.0
    boundary_confidence: float = 0.0
    structural_confidence: float = 0.0
    ai_validation_confidence: float = 0.0
    confidence_level: ConfidenceLevel = ConfidenceLevel.REVIEW

    status: QuestionStatus = QuestionStatus.EXTRACTED
    source_pages: List[int] = field(default_factory=list)
    bbox: Optional[Dict[str, float]] = None
    extraction_method: str = "hybrid"
    validation_notes: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_all_sub_parts(self) -> List["HierarchicalQuestion"]:
        parts = [self]
        for sub in self.sub_questions:
            parts.append(HierarchicalQuestion(
                question_id=sub.sub_id,
                question_number=sub.question_number,
                display_number=sub.question_number,
                question_text=sub.question_text,
                question_type=sub.question_type,
                marks=sub.marks,
                options=sub.options,
                confidence=sub.confidence,
                source_pages=sub.source_pages,
                bbox=sub.bbox,
            ))
        for alt in self.alternatives:
            parts.append(HierarchicalQuestion(
                question_id=alt.alt_id,
                question_number=alt.question_number,
                display_number=alt.question_number,
                question_text=alt.question_text,
                question_type=alt.question_type,
                marks=alt.marks,
                options=alt.options,
                confidence=alt.confidence,
                source_pages=alt.source_pages,
                bbox=alt.bbox,
            ))
        return parts

    def total_marks(self) -> float:
        total = self.marks or 0
        for sub in self.sub_questions:
            total += sub.marks or 0
        for alt in self.alternatives:
            total += alt.marks or 0
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question_id": self.question_id,
            "question_number": self.question_number,
            "display_number": self.display_number,
            "question_text": self.question_text,
            "question_type": self.question_type.value,
            "marks": self.marks,
            "section": self.section,
            "section_order": self.section_order,
            "options": [
                {
                    "option_id": o.option_id,
                    "label": o.label,
                    "text": o.text,
                    "is_correct": o.is_correct,
                    "confidence": o.confidence,
                    "bbox": o.bbox,
                }
                for o in self.options
            ],
            "sub_questions": [
                {
                    "sub_id": s.sub_id,
                    "question_number": s.question_number,
                    "question_text": s.question_text,
                    "question_type": s.question_type.value,
                    "marks": s.marks,
                    "options": [
                        {
                            "option_id": o.option_id,
                            "label": o.label,
                            "text": o.text,
                            "is_correct": o.is_correct,
                            "confidence": o.confidence,
                        }
                        for o in s.options
                    ],
                    "confidence": s.confidence,
                    "source_pages": s.source_pages,
                    "bbox": s.bbox,
                }
                for s in self.sub_questions
            ],
            "alternatives": [
                {
                    "alt_id": a.alt_id,
                    "question_number": a.question_number,
                    "question_text": a.question_text,
                    "question_type": a.question_type.value,
                    "marks": a.marks,
                    "options": [
                        {
                            "option_id": o.option_id,
                            "label": o.label,
                            "text": o.text,
                            "is_correct": o.is_correct,
                            "confidence": o.confidence,
                        }
                        for o in a.options
                    ],
                    "condition": a.condition,
                    "confidence": a.confidence,
                    "source_pages": a.source_pages,
                    "bbox": a.bbox,
                }
                for a in self.alternatives
            ],
            "shared_context_id": self.shared_context_id,
            "visual_references": [
                {
                    "element_id": v.element_id,
                    "element_type": v.element_type,
                    "description": v.description,
                    "page_number": v.page_number,
                    "bbox": v.bbox,
                    "image_path": v.image_path,
                }
                for v in self.visual_references
            ],
            "confidence": self.confidence,
            "boundary_confidence": self.boundary_confidence,
            "structural_confidence": self.structural_confidence,
            "ai_validation_confidence": self.ai_validation_confidence,
            "confidence_level": self.confidence_level.value,
            "status": self.status.value,
            "source_pages": self.source_pages,
            "bbox": self.bbox,
            "extraction_method": self.extraction_method,
            "validation_notes": self.validation_notes,
            "metadata": self.metadata,
        }


@dataclass
class AssessmentStructure:
    assessment_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: Optional[str] = None
    subject: Optional[str] = None
    instructions: List[str] = field(default_factory=list)
    sections: List[Dict[str, Any]] = field(default_factory=list)
    questions: List[HierarchicalQuestion] = field(default_factory=list)
    shared_contexts: List[SharedContext] = field(default_factory=list)
    visual_elements: List[VisualReference] = field(default_factory=list)

    total_questions: int = 0
    total_marks: float = 0.0
    avg_confidence: float = 0.0
    low_confidence_count: int = 0
    review_required_count: int = 0

    extraction_metadata: Dict[str, Any] = field(default_factory=dict)

    def calculate_stats(self):
        self.total_questions = len(self.questions)
        self.total_marks = sum(q.total_marks() for q in self.questions)
        if self.questions:
            self.avg_confidence = sum(q.confidence for q in self.questions) / len(self.questions)
        self.low_confidence_count = sum(1 for q in self.questions if q.confidence < 0.7)
        self.review_required_count = sum(1 for q in self.questions if q.confidence_level == ConfidenceLevel.REVIEW)

    def to_dict(self) -> Dict[str, Any]:
        self.calculate_stats()
        return {
            "assessment_id": self.assessment_id,
            "title": self.title,
            "subject": self.subject,
            "instructions": self.instructions,
            "sections": self.sections,
            "questions": [q.to_dict() for q in self.questions],
            "shared_contexts": [
                {
                    "context_id": c.context_id,
                    "text": c.text,
                    "context_type": c.context_type,
                    "source_pages": c.source_pages,
                    "bbox": c.bbox,
                    "associated_question_ids": c.associated_question_ids,
                }
                for c in self.shared_contexts
            ],
            "visual_elements": [
                {
                    "element_id": v.element_id,
                    "element_type": v.element_type,
                    "description": v.description,
                    "page_number": v.page_number,
                    "bbox": v.bbox,
                    "image_path": v.image_path,
                }
                for v in self.visual_elements
            ],
            "total_questions": self.total_questions,
            "total_marks": self.total_marks,
            "avg_confidence": round(self.avg_confidence, 3),
            "low_confidence_count": self.low_confidence_count,
            "review_required_count": self.review_required_count,
            "extraction_metadata": self.extraction_metadata,
        }