from app.schemas.extraction import AssessmentStructure

from app.services.question_extraction_service import (
    question_extraction_service,
)


class ExtractionService:

    """
    High-level orchestration service.

    This layer will eventually coordinate:

        OCR
          ↓
        Question extraction
          ↓
        Answer mapping
          ↓
        VLM verification
          ↓
        Final assessment structure
    """

    def extract_assessment_structure(
        self,
        raw_text: str,
    ) -> AssessmentStructure:

        return (
            question_extraction_service
            .extract_assessment_structure(
                raw_text
            )
        )


extraction_service = ExtractionService()


def extract_assessment_structure(
    raw_text: str,
) -> AssessmentStructure:

    return extraction_service.extract_assessment_structure(
        raw_text
    )