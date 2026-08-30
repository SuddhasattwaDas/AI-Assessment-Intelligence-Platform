import logging
from typing import Any, Dict, List, Optional

from app.services.llm_service import llm_service


logger = logging.getLogger(__name__)


class GradingService:

    LOW_CONFIDENCE_THRESHOLD = 0.65

    def grade_question(
        self,
        question_number: int,
        question: str,
        student_answer: Optional[str],
        maximum_marks: float,
        reference_answer: Optional[str] = None,
        rubric: Optional[List[Dict[str, Any]]] = None,
        extraction_confidence: float = 1.0,
        subject: Optional[str] = None,
    ) -> Dict[str, Any]:

        if not student_answer or not student_answer.strip():

            return {
                "question_number": question_number,
                "awarded_marks": 0.0,
                "maximum_marks": maximum_marks,
                "percentage": 0.0,
                "correctness": "unanswered",
                "strengths": [],
                "missing_points": [],
                "incorrect_points": [],
                "feedback": "No answer was detected.",
                "reasoning": "The student answer is empty.",
                "confidence": 1.0,
                "extraction_confidence": extraction_confidence,
                "final_confidence": extraction_confidence,
                "review_required": (
                    extraction_confidence
                    < self.LOW_CONFIDENCE_THRESHOLD
                ),
            }

        llm_result = llm_service.grade_answer(
            question=question,
            student_answer=student_answer,
            maximum_marks=maximum_marks,
            reference_answer=reference_answer,
            rubric=rubric,
            subject=subject,
        )

        llm_confidence = llm_result.get(
            "confidence",
            0.0,
        )

        final_confidence = self._calculate_final_confidence(
            extraction_confidence=extraction_confidence,
            llm_confidence=llm_confidence,
        )

        review_required = (
            llm_result.get("review_required", False)
            or final_confidence
            < self.LOW_CONFIDENCE_THRESHOLD
        )

        return {
            "question_number": question_number,

            **llm_result,

            "extraction_confidence": extraction_confidence,

            "final_confidence": final_confidence,

            "review_required": review_required,
        }

    def grade_assessment(
        self,
        questions: List[Dict[str, Any]],
        mapped_answers: List[Dict[str, Any]],
        subject: Optional[str] = None,
    ) -> Dict[str, Any]:

        answers_by_question = {
            item["question_number"]: item
            for item in mapped_answers
        }

        results = []

        total_awarded_marks = 0.0
        total_maximum_marks = 0.0

        for question_data in questions:

            question_number = question_data[
                "question_number"
            ]

            mapped_answer = answers_by_question.get(
                question_number,
                {}
            )

            result = self.grade_question(
                question_number=question_number,
                question=question_data.get(
                    "question",
                    ""
                ),
                student_answer=mapped_answer.get(
                    "mapped_answer"
                ),
                maximum_marks=question_data.get(
                    "maximum_marks",
                    0,
                ),
                reference_answer=question_data.get(
                    "reference_answer"
                ),
                rubric=question_data.get(
                    "rubric"
                ),
                extraction_confidence=mapped_answer.get(
                    "confidence",
                    1.0,
                ),
                subject=subject,
            )

            results.append(result)

            total_awarded_marks += (
                result["awarded_marks"]
            )

            total_maximum_marks += (
                result["maximum_marks"]
            )

        percentage = 0.0

        if total_maximum_marks > 0:
            percentage = round(
                (
                    total_awarded_marks
                    / total_maximum_marks
                )
                * 100,
                2,
            )

        review_questions = [
            result
            for result in results
            if result["review_required"]
        ]

        return {
            "total_awarded_marks": round(
                total_awarded_marks,
                2,
            ),
            "total_maximum_marks": round(
                total_maximum_marks,
                2,
            ),
            "percentage": percentage,
            "total_questions": len(results),
            "review_required_count": len(
                review_questions
            ),
            "results": results,
        }

    @staticmethod
    def _calculate_final_confidence(
        extraction_confidence: float,
        llm_confidence: float,
    ) -> float:
        """
        Confidence fusion.

        Extraction confidence represents:
        OCR + HTR + answer mapping confidence.

        LLM confidence represents:
        confidence in grading/evaluation.

        We do not blindly trust the LLM.
        """

        extraction_confidence = max(
            0.0,
            min(float(extraction_confidence), 1.0),
        )

        llm_confidence = max(
            0.0,
            min(float(llm_confidence), 1.0),
        )

        final_confidence = (
            extraction_confidence * 0.45
            + llm_confidence * 0.55
        )

        return round(final_confidence, 3)


grading_service = GradingService()