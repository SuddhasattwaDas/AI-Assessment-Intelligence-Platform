import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging
import re

logger = logging.getLogger(__name__)


@dataclass
class GradingResult:
    question_number: str
    question_text: str
    question_type: str
    marks: float
    student_answer: str
    expected_answer: Optional[str]
    is_correct: Optional[bool]
    score: float
    max_score: float
    percentage: float
    feedback: str
    key_concepts: List[str]
    confidence: float


class GradingService:
    """
    Heuristic-based grading service that evaluates student answers.
    No LLM calls - uses rule-based approach for reliability.
    """

    def __init__(self):
        self.llm_available = False

    def grade_assessment(
        self,
        assessment_id: str,
        questions: List[Dict[str, Any]],
        mappings: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Grade all questions in an assessment using heuristic-based grading.
        """
        graded_questions = []
        total_score = 0.0
        total_max_score = 0.0

        for question in questions:
            q_num = question.get("question_number", "")
            q_num_str = str(self._extract_q_num(q_num))

            # Find matching mapping
            mapping = next((m for m in mappings if str(m.get("question_number")) == q_num_str), None)

            if mapping and mapping.get("answer_found") and mapping.get("mapped_answer", "").strip():
                result = self._heuristic_grade_question(question, mapping)
            else:
                max_score = float(question.get("marks", 1) or 1)
                result = GradingResult(
                    question_number=q_num_str,
                    question_text=question.get("question_text", ""),
                    question_type=question.get("question_type", "UNKNOWN"),
                    marks=max_score,
                    student_answer="",
                    expected_answer=None,
                    is_correct=False,
                    score=0.0,
                    max_score=max_score,
                    percentage=0.0,
                    feedback="No answer provided",
                    key_concepts=[],
                    confidence=0.0,
                )

            graded_questions.append(result)
            total_score += result.score or 0.0
            total_max_score += result.max_score or 0.0

        # Sort by question number
        graded_questions.sort(key=lambda r: r.question_number)

        # Build summary
        percentage = round((total_score / total_max_score * 100) if total_max_score > 0 else 0, 2)

        return {
            "assessment_id": assessment_id,
            "total_questions": len(graded_questions),
            "total_score": round(total_score, 2),
            "max_score": round(total_max_score, 2),
            "percentage": percentage,
            "graded_questions": [self._serialize_result(g) for g in graded_questions],
            "summary": self._generate_summary(graded_questions, percentage),
        }

    def _heuristic_grade_question(
        self,
        question: Dict[str, Any],
        mapping: Dict[str, Any]
    ) -> GradingResult:
        """Heuristic grading without LLM."""
        q_num = str(mapping.get("question_number", 0))
        q_text = question.get("question_text", "")
        q_type = question.get("question_type", "UNKNOWN")
        marks = question.get("marks", 1)
        student_answer = mapping.get("mapped_answer", "")
        answer_found = mapping.get("answer_found", False)

        if not answer_found or not student_answer or len(student_answer.strip()) < 2:
            return GradingResult(
                question_number=q_num,
                question_text=q_text,
                question_type=q_type,
                marks=marks,
                student_answer=student_answer or "",
                expected_answer=None,
                is_correct=False,
                score=0.0,
                max_score=marks,
                percentage=0.0,
                feedback="No answer provided or answer too short",
                key_concepts=[],
                confidence=0.0,
            )

        # Heuristic grading based on question type
        is_correct = False
        score = 0.0
        confidence = 0.5

        # Extract key concepts from question
        key_concepts = self._extract_key_concepts(q_text)

        if q_type in ("MCQ", "MULTIPLE_SELECT", "TRUE_FALSE"):
            is_correct = self._check_mcq_answer(student_answer, question)
            score = marks if is_correct else 0

        elif q_type in ("SHORT_ANSWER", "FILL_IN_BLANK"):
            is_correct = self._check_short_answer(student_answer, q_text, key_concepts)
            score = marks * 0.7 if is_correct else marks * 0.1

        elif q_type in ("LONG_ANSWER", "CASE_BASED", "ASSERTION_REASON"):
            is_correct = self._check_long_answer(student_answer, q_text, key_concepts)
            score = marks * 0.8 if is_correct else marks * 0.2

        elif q_type == "NUMERICAL":
            is_correct = self._check_numerical_answer(student_answer)
            score = marks if is_correct else 0

        elif q_type == "DIAGRAM_BASED":
            is_correct = self._check_diagram_answer(student_answer)
            score = marks * 0.6 if is_correct else marks * 0.1

        else:
            # Unknown type - based on length and concepts
            is_correct = len(student_answer.strip()) >= 20 and any(c in student_answer.lower() for c in key_concepts)
            score = marks * 0.5 if is_correct else marks * 0.1

        percentage = round(score / marks * 100, 2) if marks > 0 else 0

        return GradingResult(
            question_number=q_num,
            question_text=q_text,
            question_type=q_type,
            marks=max(float(marks), 1.0),
            student_answer=student_answer,
            expected_answer=self._generate_expected_answer(q_text, q_type),
            is_correct=is_correct,
            score=round(score, 2),
            max_score=max(float(marks), 1.0),
            percentage=percentage,
            feedback=self._generate_feedback(is_correct, q_type, marks, score, key_concepts),
            key_concepts=key_concepts,
            confidence=0.6,
        )

    def _extract_key_concepts(self, question_text: str) -> List[str]:
        """Extract key concepts from question text."""
        concepts = []
        text_lower = question_text.lower()
        
        # Common academic concepts
        concept_patterns = [
            r'\b(definition|define)\b',
            r'\b(explain|describe)\b',
            r'\b(calculate|compute|solve)\b',
            r'\b(compare|contrast)\b',
            r'\b(analyze|analysis)\b',
            r'\b(diagram|draw|label)\b',
            r'\b(formula|equation)\b',
            r'\b(theorem|proof)\b',
            r'\b(function|variable)\b',
            r'\b(algorithm|complexity)\b',
            r'\b(cell|tissue|organ)\b',
            r'\b(photosynthesis|respiration)\b',
            r'\b(newton|force|motion)\b',
            r'\b(acid|base|ph)\b',
            r'\b(mitochondria|nucleus|chloroplast)\b',
        ]
        
        for pattern in concept_patterns:
            if re.search(pattern, text_lower):
                concepts.append(pattern.strip(r'\b'))
        
        # Also extract capitalized words that might be key terms
        words = re.findall(r'\b[A-Z][a-z]{3,}\b', question_text)
        concepts.extend(words[:5])
        
        return list(set(concepts))[:10]

    def _check_mcq_answer(self, student_answer: str, question: Dict) -> bool:
        options = question.get("options", [])
        if not options:
            return False
        student_norm = student_answer.lower().strip()
        for opt in options:
            opt_text = opt.get("text", "").lower()
            opt_label = opt.get("label", "").lower()
            if opt_label in student_norm or opt_text in student_norm:
                return True
        return False

    def _check_short_answer(self, student_answer: str, question_text: str, key_concepts: List[str]) -> bool:
        student_lower = student_answer.lower()
        text_lower = question_text.lower()
        
        # Check for key concepts in answer
        concept_matches = sum(1 for c in key_concepts if c.lower() in student_lower)
        
        # Also check for question keywords in answer
        q_words = set(re.findall(r'\b\w{4,}\b', text_lower))
        a_words = set(re.findall(r'\b\w{4,}\b', student_lower))
        overlap = len(q_words & a_words)
        
        return concept_matches >= 1 or overlap >= 3 or len(student_answer.strip()) >= 30

    def _check_long_answer(self, student_answer: str, question_text: str, key_concepts: List[str]) -> bool:
        student_lower = student_answer.lower()
        text_lower = question_text.lower()
        
        concept_matches = sum(1 for c in key_concepts if c.lower() in student_lower)
        
        q_words = set(re.findall(r'\b\w{4,}\b', text_lower))
        a_words = set(re.findall(r'\b\w{4,}\b', student_lower))
        overlap = len(q_words & a_words)
        
        # Long answers need more content and concept coverage
        return (concept_matches >= 2 and len(student_answer) >= 50) or overlap >= 5

    def _check_numerical_answer(self, student_answer: str) -> bool:
        # Check if answer contains numbers
        return bool(re.search(r'\d+', student_answer))

    def _check_diagram_answer(self, student_answer: str) -> bool:
        diagram_keywords = ["diagram", "label", "draw", "figure", "arrow", "part", "structure"]
        student_lower = student_answer.lower()
        return any(kw in student_lower for kw in diagram_keywords)

    def _generate_expected_answer(self, question_text: str, question_type: str) -> str:
        if question_type in ("MCQ", "MULTIPLE_SELECT", "TRUE_FALSE"):
            return "Correct option selected"
        elif question_type in ("SHORT_ANSWER", "FILL_IN_BLANK"):
            return "Brief answer with key concepts"
        elif question_type in ("LONG_ANSWER", "CASE_BASED"):
            return "Detailed explanation with examples"
        elif question_type == "NUMERICAL":
            return "Numerical answer with units"
        elif question_type == "DIAGRAM_BASED":
            return "Labeled diagram with description"
        return "Relevant answer addressing the question"

    def _generate_feedback(self, is_correct: bool, q_type: str, marks: float, score: float, key_concepts: List[str]) -> str:
        if is_correct:
            if marks == score:
                return f"Correct answer. Well done! Key concepts covered: {', '.join(key_concepts[:3]) if key_concepts else 'topic'}"
            else:
                return f"Partially correct. Some concepts addressed: {', '.join(key_concepts[:3]) if key_concepts else 'topic'}"
        else:
            if q_type in ("MCQ", "TRUE_FALSE"):
                return "Incorrect option selected. Review the concept."
            elif q_type in ("SHORT_ANSWER", "FILL_IN_BLANK"):
                return f"Answer missing key concepts: {', '.join(key_concepts[:3]) if key_concepts else 'review material'}"
            elif q_type in ("LONG_ANSWER", "CASE_BASED"):
                return f"Insufficient detail. Expected coverage of: {', '.join(key_concepts[:5]) if key_concepts else 'main topics'}"
            else:
                return "Answer does not address the question. Review the topic."

    def _extract_q_num(self, q_str: str) -> str:
        if isinstance(q_str, int):
            return str(q_str)
        match = re.search(r"(\d+)", str(q_str))
        return match.group(1) if match else "0"

    def _serialize_result(self, result: GradingResult) -> Dict[str, Any]:
        return {
            "question_number": result.question_number,
            "question_text": result.question_text,
            "question_type": result.question_type,
            "marks": result.marks,
            "student_answer": result.student_answer,
            "expected_answer": result.expected_answer,
            "is_correct": result.is_correct,
            "score": result.score,
            "max_score": result.max_score,
            "percentage": result.percentage,
            "feedback": result.feedback,
            "key_concepts": result.key_concepts,
            "confidence": result.confidence,
        }

    def _generate_summary(self, results: List[GradingResult], percentage: float) -> Dict[str, Any]:
        correct = sum(1 for r in results if r.is_correct)
        partially_correct = sum(1 for r in results if r.score > 0 and not r.is_correct)
        incorrect = sum(1 for r in results if r.score == 0)

        by_type = {}
        for r in results:
            t = r.question_type
            if t not in by_type:
                by_type[t] = {"total": 0, "score": 0, "max": 0}
            by_type[t]["total"] += 1
            by_type[t]["score"] += r.score
            by_type[t]["max"] += r.max_score

        type_summary = {}
        for t, data in by_type.items():
            type_summary[t] = {
                "questions": data["total"],
                "earned": round(data["score"], 2),
                "max": data["max"],
                "percentage": round(data["score"] / data["max"] * 100, 2) if data["max"] > 0 else 0,
            }

        if percentage >= 90:
            grade = "A+"
        elif percentage >= 80:
            grade = "A"
        elif percentage >= 70:
            grade = "B"
        elif percentage >= 60:
            grade = "C"
        elif percentage >= 50:
            grade = "D"
        else:
            grade = "F"

        strengths = []
        weaknesses = []
        for t, data in by_type.items():
            avg = data["score"] / data["max"] * 100 if data["max"] > 0 else 0
            if avg >= 70:
                strengths.append(f"Strong in {t} ({avg:.0f}% avg)")
            elif avg < 50:
                weaknesses.append(f"Needs improvement in {t} ({avg:.0f}% avg)")

        return {
            "overall_percentage": percentage,
            "grade": grade,
            "correct_count": correct,
            "partially_correct_count": partially_correct,
            "incorrect_count": incorrect,
            "total_questions": len(results),
            "by_question_type": type_summary,
            "strengths": strengths,
            "areas_for_improvement": weaknesses,
        }


grading_service = GradingService()