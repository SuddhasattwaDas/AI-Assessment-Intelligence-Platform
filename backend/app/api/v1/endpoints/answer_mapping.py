from fastapi import APIRouter, HTTPException

from app.services.assessment_store import assessment_store
from app.services.mapping_service import map_answers


router = APIRouter()


@router.post("/{assessment_id}/map")
def map_assessment_answers(assessment_id: str):

    assessment = assessment_store.get(assessment_id)

    if not assessment:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    if not assessment["extracted"]:
        raise HTTPException(
            status_code=400,
            detail="Extraction must be completed before answer mapping"
        )

    extraction_result = assessment["extraction_result"]

    questions = extraction_result["questions"]

    answers = extraction_result["extracted_answers"]

    mapping_result = map_answers(
        questions,
        answers
    )

    assessment["mapped"] = True
    assessment["status"] = "mapped"

    assessment["mapping_result"] = mapping_result

    return {
        "assessment_id": assessment_id,
        "status": "mapped",
        "message": "Answers mapped successfully",
        "data": mapping_result
    }