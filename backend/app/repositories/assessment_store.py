from typing import Any, Optional
from uuid import uuid4


class AssessmentStore:
    """
    In-memory storage for assessments.

    This can later be replaced with a database repository
    without changing the API/service layer significantly.
    """

    def __init__(self):
        self._assessments: dict[str, dict[str, Any]] = {}

    def create(
        self,
        question_paper_filename: str,
        answer_sheet_filename: str,
        question_paper_path: Optional[str] = None,
        answer_sheet_path: Optional[str] = None,
    ) -> dict[str, Any]:

        assessment_id = str(uuid4())

        assessment = {
            "assessment_id": assessment_id,
            "status": "uploaded",

            "question_paper": {
                "filename": question_paper_filename,
                "path": question_paper_path,
            },

            "answer_sheet": {
                "filename": answer_sheet_filename,
                "path": answer_sheet_path,
            },

            "ocr_data": {
                "question_paper_text": None,
                "answer_sheet_text": None,
            },

            "extracted_data": {
                "questions": []
            },

            "mapped_answers": [],
        }

        self._assessments[assessment_id] = assessment

        return assessment

    def get(self, assessment_id: str) -> Optional[dict[str, Any]]:
        return self._assessments.get(assessment_id)

    def update_status(
        self,
        assessment_id: str,
        status: str,
    ) -> Optional[dict[str, Any]]:

        assessment = self.get(assessment_id)

        if assessment is None:
            return None

        assessment["status"] = status

        return assessment

    def save_ocr_data(
        self,
        assessment_id: str,
        question_paper_text: str,
        answer_sheet_text: str,
    ) -> Optional[dict[str, Any]]:

        assessment = self.get(assessment_id)

        if assessment is None:
            return None

        assessment["ocr_data"] = {
            "question_paper_text": question_paper_text,
            "answer_sheet_text": answer_sheet_text,
        }

        assessment["status"] = "ocr_completed"

        return assessment

    def save_extracted_questions(
        self,
        assessment_id: str,
        questions: list[dict[str, Any]],
    ) -> Optional[dict[str, Any]]:

        assessment = self.get(assessment_id)

        if assessment is None:
            return None

        assessment["extracted_data"] = {
            "questions": questions
        }

        assessment["status"] = "extracted"

        return assessment

    def save_mapped_answers(
        self,
        assessment_id: str,
        mapped_answers: list[dict[str, Any]],
    ) -> Optional[dict[str, Any]]:

        assessment = self.get(assessment_id)

        if assessment is None:
            return None

        assessment["mapped_answers"] = mapped_answers
        assessment["status"] = "mapped"

        return assessment

    def delete(
        self,
        assessment_id: str,
    ) -> bool:

        if assessment_id not in self._assessments:
            return False

        del self._assessments[assessment_id]

        return True


assessment_store = AssessmentStore()