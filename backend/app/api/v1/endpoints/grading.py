from fastapi import APIRouter, HTTPException

from app.services.assessment_service import (
    assessment_service
)

from app.services.grading_service import (
    grading_service
)


router = APIRouter(
    prefix="/api/v1/assessments",
    tags=["Grading"]
)


@router.post(
    "/{assessment_id}/grade"
)
def grade_assessment(
    assessment_id: str
):

    assessment_path = (
        assessment_service.get_assessment_path(
            assessment_id
        )
    )

    if assessment_path is None:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    try:

        result = (
            grading_service.grade_assessment(
                assessment_id,
                assessment_path
            )
        )

        return result

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )