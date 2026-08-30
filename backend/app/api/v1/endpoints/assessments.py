import uuid

from fastapi import APIRouter

from pydantic import BaseModel

from app.services.assessment_service import (
    assessment_service
)


router = APIRouter(
    prefix="/assessments",
    tags=["Assessments"]
)


class AssessmentCreateRequest(
    BaseModel
):

    title: str

    subject: str | None = None


@router.post("/")
async def create_assessment(
    request: AssessmentCreateRequest
):

    assessment_id = str(
        uuid.uuid4()
    )

    assessment_data = {

        "id": assessment_id,

        "title": request.title,

        "subject": request.subject
    }

    result = await assessment_service.create_assessment(

        assessment_id,

        assessment_data
    )

    return {

        "success": True,

        "data": result
    }


@router.get(
    "/{assessment_id}"
)
async def get_assessment(
    assessment_id: str
):

    assessment = await assessment_service.get_assessment(
        assessment_id
    )

    if not assessment:

        return {

            "success": False,

            "message": "Assessment not found"
        }

    return {

        "success": True,

        "data": assessment
    }