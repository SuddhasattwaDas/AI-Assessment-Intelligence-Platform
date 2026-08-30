from fastapi import APIRouter, HTTPException

from app.services.extraction_service import ExtractionService
from app.storage.assessment_store import assessment_store


router = APIRouter()

extraction_service = ExtractionService()


@router.post(
    "/{assessment_id}/extract"
)
def extract_structure(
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

    question_paper_text = assessment.get(
        "question_paper_text"
    )

    if not question_paper_text:
        raise HTTPException(
            status_code=400,
            detail="Question paper OCR has not been completed"
        )

    questions = extraction_service.extract_questions(
        question_paper_text
    )

    assessment["questions"] = questions

    assessment["status"] = "extracted"

    assessment_store.update(
        assessment_id,
        assessment
    )

    return {
        "assessment_id": assessment_id,
        "status": "extracted",
        "message": "Structure extracted successfully",
        "data": {
            "total_questions": len(questions),
            "questions": questions
        }
    }