from fastapi import APIRouter, HTTPException

from app.schemas.extraction import ExtractionRequest
from app.schemas.question import QuestionExtractionResult

from app.services.question_extraction_service import (
    question_extraction_service,
)


router = APIRouter(
    prefix="/questions",
    tags=["Question Extraction"],
)


@router.post(
    "/extract",
    response_model=QuestionExtractionResult,
)
async def extract_questions(
    request: ExtractionRequest,
):

    try:

        result = (
            question_extraction_service.extract_questions(
                request.raw_text
            )
        )

        return result

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Question extraction failed: {str(error)}"
            ),
        )