from fastapi import (
    APIRouter,
    HTTPException
)

from app.services.assessment_store import (
    assessment_store
)

from app.services.mapping_service import (
    process_answer_mapping
)


router = APIRouter()


@router.post(
    "/{assessment_id}/map"
)
def map_assessment_answers(
    assessment_id: str
):

    assessment = assessment_store.get(
        assessment_id
    )

    if not assessment:

        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    questions = assessment.get(
        "questions",
        []
    )

    if not questions:

        raise HTTPException(
            status_code=400,
            detail=(
                "Questions not extracted. "
                "Run extraction first."
            )
        )

    answer_sheet_text = assessment.get(
        "answer_sheet_text"
    )

    if not answer_sheet_text:

        raise HTTPException(
            status_code=400,
            detail=(
                "Answer sheet OCR text not found. "
                "Run OCR first."
            )
        )

    result = process_answer_mapping(
        questions=questions,
        answer_sheet_text=answer_sheet_text
    )

    assessment["mapped_answers"] = (
        result["mapped_answers"]
    )

    assessment["status"] = "mapped"

    assessment_store.update(
        assessment_id,
        assessment
    )

    return {
        "assessment_id": assessment_id,
        "status": "mapped",
        "message": (
            "Answers mapped successfully"
        ),
        "data": result
    }