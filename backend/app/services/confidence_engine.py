from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from app.domain.hierarchical_question import (
    HierarchicalQuestion,
    ConfidenceLevel,
    QuestionStatus,
    AssessmentStructure,
)
from app.domain.unified_document import UnifiedDocument


@dataclass
class ConfidenceBreakdown:
    boundary: float
    structural: float
    ai_validation: float
    cross_consistency: float
    final: float
    level: ConfidenceLevel


class ConfidenceEngine:
    HIGH_THRESHOLD = 0.90
    MEDIUM_THRESHOLD = 0.70
    LOW_THRESHOLD = 0.50

    WEIGHTS = {
        "boundary": 0.25,
        "structural": 0.25,
        "ai_validation": 0.35,
        "cross_consistency": 0.15,
    }

    def __init__(self):
        self.high_threshold = self.HIGH_THRESHOLD
        self.medium_threshold = self.MEDIUM_THRESHOLD

    def calculate_question_confidence(
        self,
        question: HierarchicalQuestion,
        all_questions: List[HierarchicalQuestion],
        document: UnifiedDocument,
    ) -> ConfidenceBreakdown:
        boundary = question.boundary_confidence
        structural = question.structural_confidence
        ai_validation = question.ai_validation_confidence

        cross_consistency = self._calculate_cross_consistency(question, all_questions, document)

        final = (
            boundary * self.WEIGHTS["boundary"] +
            structural * self.WEIGHTS["structural"] +
            ai_validation * self.WEIGHTS["ai_validation"] +
            cross_consistency * self.WEIGHTS["cross_consistency"]
        )

        if final >= self.high_threshold:
            level = ConfidenceLevel.HIGH
        elif final >= self.medium_threshold:
            level = ConfidenceLevel.MEDIUM
        elif final >= self.LOW_THRESHOLD:
            level = ConfidenceLevel.LOW
        else:
            level = ConfidenceLevel.REVIEW

        return ConfidenceBreakdown(
            boundary=boundary,
            structural=structural,
            ai_validation=ai_validation,
            cross_consistency=cross_consistency,
            final=round(final, 3),
            level=level,
        )

    def _calculate_cross_consistency(
        self,
        question: HierarchicalQuestion,
        all_questions: List[HierarchicalQuestion],
        document: UnifiedDocument,
    ) -> float:
        score = 0.5

        if self._check_sequential_numbering(question, all_questions):
            score += 0.2

        if self._check_section_consistency(question, all_questions):
            score += 0.15

        if self._check_marks_consistency(question, all_questions):
            score += 0.1

        if self._check_type_distribution(question, all_questions):
            score += 0.05

        return min(score, 1.0)

    def _check_sequential_numbering(self, question: HierarchicalQuestion, all_questions: List[HierarchicalQuestion]) -> bool:
        try:
            q_num = int(question.display_number)
            expected_prev = q_num - 1
            expected_next = q_num + 1

            has_prev = any(int(q.display_number) == expected_prev for q in all_questions if q.display_number.isdigit())
            has_next = any(int(q.display_number) == expected_next for q in all_questions if q.display_number.isdigit())

            if q_num == 1:
                return has_next
            return has_prev or has_next
        except ValueError:
            return True

    def _check_section_consistency(self, question: HierarchicalQuestion, all_questions: List[HierarchicalQuestion]) -> bool:
        if not question.section:
            return True
        same_section = [q for q in all_questions if q.section == question.section]
        return len(same_section) > 1

    def _check_marks_consistency(self, question: HierarchicalQuestion, all_questions: List[HierarchicalQuestion]) -> bool:
        if not question.marks:
            return True
        same_type = [q for q in all_questions if q.question_type == question.question_type and q.marks]
        if not same_type:
            return True
        avg_marks = sum(q.marks for q in same_type) / len(same_type)
        return abs(question.marks - avg_marks) <= avg_marks * 0.5

    def _check_type_distribution(self, question: HierarchicalQuestion, all_questions: List[HierarchicalQuestion]) -> bool:
        type_counts = {}
        for q in all_questions:
            type_counts[q.question_type] = type_counts.get(q.question_type, 0) + 1
        total = len(all_questions)
        if total == 0:
            return True
        question_type_ratio = type_counts.get(question.question_type, 0) / total
        return question_type_ratio < 0.8

    def calculate_assessment_confidence(self, structure: AssessmentStructure) -> Dict[str, Any]:
        if not structure.questions:
            return {
                "global_confidence": 0.0,
                "level": ConfidenceLevel.REVIEW,
                "distribution": {},
            }

        confidences = [q.confidence for q in structure.questions]
        avg_confidence = sum(confidences) / len(confidences)

        distribution = {
            "high": sum(1 for c in confidences if c >= self.high_threshold),
            "medium": sum(1 for c in confidences if self.medium_threshold <= c < self.high_threshold),
            "low": sum(1 for c in confidences if self.LOW_THRESHOLD <= c < self.medium_threshold),
            "review": sum(1 for c in confidences if c < self.LOW_THRESHOLD),
        }

        if avg_confidence >= self.high_threshold:
            level = ConfidenceLevel.HIGH
        elif avg_confidence >= self.medium_threshold:
            level = ConfidenceLevel.MEDIUM
        elif avg_confidence >= self.LOW_THRESHOLD:
            level = ConfidenceLevel.LOW
        else:
            level = ConfidenceLevel.REVIEW

        return {
            "global_confidence": round(avg_confidence, 3),
            "level": level,
            "distribution": distribution,
            "total_questions": len(structure.questions),
        }

    def update_question_confidence(self, question: HierarchicalQuestion, breakdown: ConfidenceBreakdown):
        question.confidence = breakdown.final
        question.confidence_level = breakdown.level
        if breakdown.level == ConfidenceLevel.HIGH:
            question.status = QuestionStatus.VALIDATED
        elif breakdown.level == ConfidenceLevel.REVIEW:
            question.status = QuestionStatus.REVIEW_REQUIRED
        else:
            question.status = QuestionStatus.EXTRACTED


class ConsistencyChecker:
    def __init__(self):
        self.engine = ConfidenceEngine()

    def check_assessment(self, structure: AssessmentStructure) -> Dict[str, Any]:
        issues = []
        warnings = []
        suggestions = []

        issues.extend(self._check_numbering_gaps(structure))
        issues.extend(self._check_duplicate_numbers(structure))
        warnings.extend(self._check_marks_distribution(structure))
        warnings.extend(self._check_type_balance(structure))
        suggestions.extend(self._suggest_improvements(structure))

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "suggestions": suggestions,
            "consistency_score": self._calculate_consistency_score(structure),
        }

    def _check_numbering_gaps(self, structure: AssessmentStructure) -> List[Dict[str, Any]]:
        issues = []
        numbers = []
        for q in structure.questions:
            try:
                numbers.append(int(q.display_number))
            except ValueError:
                pass

        if numbers:
            numbers.sort()
            expected = set(range(1, max(numbers) + 1))
            actual = set(numbers)
            missing = expected - actual
            for m in missing:
                issues.append({
                    "type": "missing_question",
                    "question_number": f"Q{m}",
                    "severity": "high",
                    "message": f"Question Q{m} appears to be missing from sequence",
                })
        return issues

    def _check_duplicate_numbers(self, structure: AssessmentStructure) -> List[Dict[str, Any]]:
        issues = []
        seen = {}
        for q in structure.questions:
            if q.display_number in seen:
                issues.append({
                    "type": "duplicate_question",
                    "question_number": q.question_number,
                    "severity": "high",
                    "message": f"Duplicate question number: {q.question_number}",
                })
            seen[q.display_number] = q.question_id
        return issues

    def _check_marks_distribution(self, structure: AssessmentStructure) -> List[Dict[str, Any]]:
        warnings = []
        marks_by_type = {}
        for q in structure.questions:
            if q.marks:
                t = q.question_type.value
                if t not in marks_by_type:
                    marks_by_type[t] = []
                marks_by_type[t].append(q.marks)

        for qtype, marks_list in marks_by_type.items():
            if len(marks_list) > 1:
                avg = sum(marks_list) / len(marks_list)
                for m in marks_list:
                    if abs(m - avg) > avg * 0.5:
                        warnings.append({
                            "type": "marks_inconsistency",
                            "question_type": qtype,
                            "severity": "medium",
                            "message": f"Question of type {qtype} has marks {m} deviating from average {avg:.1f}",
                        })
        return warnings

    def _check_type_balance(self, structure: AssessmentStructure) -> List[Dict[str, Any]]:
        warnings = []
        type_counts = {}
        for q in structure.questions:
            type_counts[q.question_type.value] = type_counts.get(q.question_type.value, 0) + 1

        total = len(structure.questions)
        for qtype, count in type_counts.items():
            ratio = count / total
            if ratio > 0.7:
                warnings.append({
                    "type": "type_imbalance",
                    "question_type": qtype,
                    "severity": "medium",
                    "message": f"Question type {qtype} dominates ({ratio*100:.0f}% of questions)",
                })
        return warnings

    def _suggest_improvements(self, structure: AssessmentStructure) -> List[Dict[str, Any]]:
        suggestions = []
        low_conf = [q for q in structure.questions if q.confidence < 0.7]
        if low_conf:
            suggestions.append({
                "type": "review_low_confidence",
                "count": len(low_conf),
                "message": f"{len(low_conf)} questions have low confidence and should be reviewed",
            })

        no_marks = [q for q in structure.questions if not q.marks]
        if no_marks:
            suggestions.append({
                "type": "missing_marks",
                "count": len(no_marks),
                "message": f"{len(no_marks)} questions have no marks assigned",
            })

        return suggestions

    def _calculate_consistency_score(self, structure: AssessmentStructure) -> float:
        score = 1.0
        
        # Calculate issues directly without calling check_assessment to avoid recursion
        issues_count = len(self._check_numbering_gaps(structure))
        warnings_count = len(self._check_duplicate_numbers(structure))
        warnings_count += len(self._check_marks_distribution(structure))
        warnings_count += len(self._check_type_balance(structure))
        
        score -= issues_count * 0.1
        score -= warnings_count * 0.05
        return max(0.0, min(1.0, score))


confidence_engine = ConfidenceEngine()
consistency_checker = ConsistencyChecker()