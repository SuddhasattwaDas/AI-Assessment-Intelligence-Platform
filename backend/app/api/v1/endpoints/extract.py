from fastapi import APIRouter, HTTPException

from app.services.assessment_store import assessment_store
from app.services.extraction_service import extraction_service


router = APIRouter(
    prefix="/assessments",
    tags=["Extraction"]
)


@router.post(
    "/{assessment_id}/extract"
)
async def extract_structure(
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

    if not assessment.get("ocr_completed"):

        raise HTTPException(
            status_code=400,
            detail="Please run OCR before extraction"
        )

    try:

        ocr_result = assessment.get(
            "ocr_result",
            {}
        )

        question_paper_text = (
            ocr_result
            .get("question_paper", {})
            .get("text", "")
        )

        if not question_paper_text:

            raise HTTPException(
                status_code=400,
                detail="Question paper OCR text not found"
            )

        questions = extraction_service.extract_questions(
            question_paper_text
        )

        result = {
            "questions": questions
        }

        assessment_store.update(
            assessment_id,
            {
                "status": "extracted",
                "extracted": True,
                "extraction_result": result
            }
        )

        return {
            "assessment_id": assessment_id,
            "status": "extracted",
            "message": "Structure extracted successfully",
            "data": result
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )