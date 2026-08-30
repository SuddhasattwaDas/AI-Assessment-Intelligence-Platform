from fastapi import APIRouter, HTTPException

from app.schemas.extraction import (
    ExtractionRequest,
    AssessmentStructure,
    QuestionExtractionResponse,
)

from app.services.extraction_service import (
    extract_assessment_structure,
)

from app.services.question_extraction_service import (
    question_extraction_service,
)


router = APIRouter(
    prefix="/extraction",
    tags=["Assessment Extraction"],
)


# ============================================================
# STUDENT ANSWER EXTRACTION + MAPPING
# ============================================================

@router.post(
    "/structure",
    response_model=AssessmentStructure,
)
async def extract_structure(
    request: ExtractionRequest,
):

    try:

        result = extract_assessment_structure(
            request.raw_text
        )

        return result

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


# ============================================================
# QUESTION PAPER EXTRACTION
# NEW ENDPOINT
# ============================================================

@router.post(
    "/questions",
    response_model=QuestionExtractionResponse,
)
async def extract_questions(
    request: ExtractionRequest,
):

    try:

        result = (
            question_extraction_service
            .extract_questions(
                request.raw_text
            )
        )

        return result

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error),
        )