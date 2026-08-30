from typing import Optional


class AssessmentRepository:
    """
    Temporary in-memory repository.

    No database is required for this assignment, so assessments
    are stored in memory while the FastAPI server is running.
    """

    def __init__(self):
        self._assessments: dict[str, object] = {}

    def create(
        self,
        assessment_id: str,
        assessment: object,
    ) -> None:
        self._assessments[assessment_id] = assessment

    def get(
        self,
        assessment_id: str,
    ) -> Optional[object]:
        return self._assessments.get(
            assessment_id
        )

    def update(
        self,
        assessment_id: str,
        assessment: object,
    ) -> None:
        if assessment_id not in self._assessments:
            raise KeyError(
                f"Assessment not found: {assessment_id}"
            )

        self._assessments[assessment_id] = assessment

    def delete(
        self,
        assessment_id: str,
    ) -> bool:
        if assessment_id in self._assessments:
            del self._assessments[assessment_id]
            return True

        return False


# Singleton repository instance
assessment_repository = AssessmentRepository()