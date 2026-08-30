from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.services.assessment_store import assessment_store


router = APIRouter()


@router.post("/{assessment_id}/normalize")
def normalize_assessment(assessment_id: str):

    assessment = assessment_store.get(
        assessment_id
    )

    if assessment is None:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    question_paper_path = Path(
        assessment["question_paper"]["path"]
    )

    answer_sheet_path = Path(
        assessment["answer_sheet"]["path"]
    )

    if not question_paper_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Question paper file not found"
        )

    if not answer_sheet_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Answer sheet file not found"
        )

    assessment_store.update(
        assessment_id,
        {
            "status": "normalized",
            "normalized": True
        }
    )

    return {
        "assessment_id": assessment_id,
        "status": "normalized",
        "message": "Assessment normalized successfully"
    }