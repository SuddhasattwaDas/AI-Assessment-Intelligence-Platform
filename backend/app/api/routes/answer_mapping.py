from fastapi import (
    APIRouter,
    HTTPException,
    status
)

from app.services.storage_service import (
    StorageService
)

from app.services.answer_mapping_service import (
    AnswerMappingService
)


router = APIRouter(
    prefix="/api/v1/assessments",
    tags=["Answer Mapping"]
)


storage_service = StorageService()

answer_mapping_service = (
    AnswerMappingService()
)


@router.post(
    "/{assessment_id}/map",
    summary="Map Assessment Answers"
)
def map_assessment_answers(
    assessment_id: str
):

    try:

        assessment_dir = (
            storage_service
            .get_assessment_directory(
                assessment_id
            )
        )

        if not assessment_dir.exists():

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assessment not found"
            )

        ocr_file = (
            assessment_dir /
            "ocr_result.json"
        )

        extraction_file = (
            assessment_dir /
            "extracted_questions.json"
        )

        if not ocr_file.exists():

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "OCR result not found. "
                    "Run /ocr first."
                )
            )

        if not extraction_file.exists():

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Extracted questions not found. "
                    "Run /extract first."
                )
            )

        ocr_data = (
            storage_service
            .load_json(
                ocr_file
            )
        )

        extraction_data = (
            storage_service
            .load_json(
                extraction_file
            )
        )

        answer_text = (
            ocr_data
            .get(
                "answer_sheet",
                {}
            )
            .get(
                "text",
                ""
            )
        )

        if not answer_text.strip():

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Answer sheet OCR text is empty."
                )
            )

        questions = (
            extraction_data
            .get(
                "questions",
                []
            )
        )

        extracted_answers = (
            answer_mapping_service
            .extract_answers(
                answer_text
            )
        )

        mapped_answers = (
            answer_mapping_service
            .map_answers(
                questions=questions,
                extracted_answers=extracted_answers
            )
        )

        answer_mapping_service.save_mapping(
            assessment_dir,
            mapped_answers
        )

        answers_found = sum(
            1
            for item in mapped_answers
            if item["answer_found"]
        )

        return {

            "assessment_id": assessment_id,

            "status": (
                "mapping_completed"
            ),

            "total_questions": len(
                questions
            ),

            "answers_found": answers_found,

            "answers_not_found": (
                len(questions)
                - answers_found
            ),

            "mapped_answers": (
                mapped_answers
            )
        }

    except HTTPException:

        raise

    except Exception as error:

        raise HTTPException(
            status_code=(
                status
                .HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail=(
                "Failed to map answers: "
                f"{str(error)}"
            )
        )