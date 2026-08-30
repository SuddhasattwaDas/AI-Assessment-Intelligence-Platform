from typing import Any


class AssessmentService:

    def __init__(self):

        self.assessments: dict[str, Any] = {}


    async def create_assessment(
        self,
        assessment_id: str,
        data: dict
    ):

        self.assessments[assessment_id] = data

        return data


    async def get_assessment(
        self,
        assessment_id: str
    ):

        return self.assessments.get(
            assessment_id
        )


assessment_service = AssessmentService()