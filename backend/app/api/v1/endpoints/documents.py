from fastapi import (
    APIRouter,
    HTTPException,
)

from app.domain.enums import ProcessingStatus
from app.repositories.assessment_repository import (
    assessment_repository,
)
from app.services.document_normalizer import (
    document_normalizer,
)


router = APIRouter(
    prefix="/assessments",
)


@router.post(
    "/{assessment_id}/normalize"
)
async def normalize_assessment(
    assessment_id: str,
):

    # ------------------------------------------
    # 1. Get assessment
    # ------------------------------------------

    assessment = assessment_repository.get(
        assessment_id
    )

    if assessment is None:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found.",
        )

    # ------------------------------------------
    # 2. Validate uploaded files
    # ------------------------------------------

    if assessment.question_paper is None:
        raise HTTPException(
            status_code=400,
            detail="Question paper is missing.",
        )

    if assessment.answer_sheet is None:
        raise HTTPException(
            status_code=400,
            detail="Answer sheet is missing.",
        )

    # ------------------------------------------
    # 3. Update processing status
    # ------------------------------------------

    assessment.status = (
        ProcessingStatus.NORMALIZING
    )

    assessment_repository.update(
        assessment_id,
        assessment,
    )

    try:

        # ------------------------------------------
        # 4. Normalize question paper
        # ------------------------------------------

        question_document = (
            document_normalizer.normalize(
                source_path=(
                    assessment.question_paper.file_path
                ),
                document_id=(
                    f"{assessment_id}_question"
                ),
                document_type="question_paper",
            )
        )

        # ------------------------------------------
        # 5. Normalize answer sheet
        # ------------------------------------------

        answer_document = (
            document_normalizer.normalize(
                source_path=(
                    assessment.answer_sheet.file_path
                ),
                document_id=(
                    f"{assessment_id}_answer"
                ),
                document_type="answer_sheet",
            )
        )

        # ------------------------------------------
        # 6. Store normalized documents
        # ------------------------------------------

        assessment.question_document = (
            question_document
        )

        assessment.answer_document = (
            answer_document
        )

        # Normalization completed
        assessment.status = (
            ProcessingStatus.NORMALIZED
        )

        assessment_repository.update(
            assessment_id,
            assessment,
        )

        # ------------------------------------------
        # 7. Return page information
        # ------------------------------------------

        return {
            "assessment_id": assessment_id,

            "status": (
                assessment.status.value
            ),

            "question_paper": {
                "pages": len(
                    question_document.pages
                ),

                "page_sizes": [
                    {
                        "page": page.page_number,
                        "width": page.width,
                        "height": page.height,
                    }
                    for page in (
                        question_document.pages
                    )
                ],
            },

            "answer_sheet": {
                "pages": len(
                    answer_document.pages
                ),

                "page_sizes": [
                    {
                        "page": page.page_number,
                        "width": page.width,
                        "height": page.height,
                    }
                    for page in (
                        answer_document.pages
                    )
                ],
            },
        }

    except Exception as error:

        assessment.status = (
            ProcessingStatus.FAILED
        )

        assessment_repository.update(
            assessment_id,
            assessment,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Document normalization failed: "
                f"{str(error)}"
            ),
        )