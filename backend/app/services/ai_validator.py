import json
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

from app.core.config import settings
from app.domain.hierarchical_question import (
    HierarchicalQuestion,
    QuestionType,
    QuestionStatus,
    ConfidenceLevel,
    QuestionOption,
    SubQuestion,
    AlternativeQuestion,
)
from app.domain.unified_document import UnifiedDocument, BlockType

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    is_valid: bool
    confidence: float
    corrected_question: Optional[HierarchicalQuestion] = None
    issues: List[str] = None
    suggestions: List[str] = None

    def __post_init__(self):
        if self.issues is None:
            self.issues = []
        if self.suggestions is None:
            self.suggestions = []


class AIValidator:
    """Rule-based validator - no LLM calls."""
    
    def __init__(self):
        self.client = None
        self.model = None

    def is_available(self) -> bool:
        return False

    def validate_question(
        self,
        question: HierarchicalQuestion,
        document: UnifiedDocument,
    ) -> ValidationResult:
        return ValidationResult(
            is_valid=True,
            confidence=question.confidence,
            issues=["AI validation disabled - using rule-based confidence only"],
        )

    def validate_assessment(
        self,
        structure: 'AssessmentStructure',
        document: UnifiedDocument,
    ) -> Dict[str, Any]:
        return {
            "validated": False,
            "reason": "AI validation disabled - using rule-based confidence only",
            "global_confidence": structure.avg_confidence,
        }


ai_validator = AIValidator()