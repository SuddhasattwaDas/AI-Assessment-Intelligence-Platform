from pathlib import Path

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    UploadFile
)

from app.models.schemas import (
    AssessmentStatus,
    BasicResponse,
    CreateAssessmentResponse,
    ExtractResponse,
    ExtractResponseData,
    FileInfo,
    MapResponse,
    MapResponseData,
    MappingDebug,
    OCRData,
    OCRResponse
)

from app.services.storage import (
    StorageService
)

from app.services.pdf_service import (
    PDFService
)

from app.services.ocr_service import (
    OCRService
)

from app.services.extraction_service import (
    ExtractionService
)

from app.services.answer_extraction_service import (
    AnswerExtractionService
)

from app.services.mapping_service import (
    MappingService
)


router = APIRouter(
    prefix="/api/v1/assessments",
    tags=["Assessments"]
)


def validate_pdf(
    file: UploadFile
):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="File is required"
        )

    if not file.filename.lower().endswith(
        ".pdf"
    ):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )


@router.post(
    "/",
    response_model=CreateAssessmentResponse
)
async def create_assessment(

    question_paper: UploadFile = File(...),

    answer_sheet: UploadFile = File(...)

):

    validate_pdf(
        question_paper
    )

    validate_pdf(
        answer_sheet
    )

    assessment_id = (
        StorageService.create_assessment_id()
    )

    assessment_dir = (
        StorageService.get_assessment_dir(
            assessment_id
        )
    )

    assessment_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    question_path = (
        assessment_dir /
        "question_paper.pdf"
    )

    answer_path = (
        assessment_dir /
        "answer_sheet.pdf"
    )

    await StorageService.save_upload(
        question_paper,
        question_path
    )

    await StorageService.save_upload(
        answer_sheet,
        answer_path
    )

    metadata = {

        "assessment_id":
        assessment_id,

        "status":
        AssessmentStatus.UPLOADED.value,

        "question_paper":
        question_paper.filename,

        "answer_sheet":
        answer_sheet.filename
    }

    StorageService.save_json(
        assessment_dir /
        "metadata.json",
        metadata
    )

    return CreateAssessmentResponse(

        assessment_id=assessment_id,

        status=AssessmentStatus.UPLOADED,

        question_paper=FileInfo(
            filename=question_paper.filename
        ),

        answer_sheet=FileInfo(
            filename=answer_sheet.filename
        )
    )


@router.get(
    "/{assessment_id}"
)
def get_assessment(
    assessment_id: str
):

    assessment_dir = (
        StorageService.ensure_assessment_exists(
            assessment_id
        )
    )

    metadata = StorageService.load_json(
        assessment_dir /
        "metadata.json"
    )

    return metadata


@router.post(
    "/{assessment_id}/normalize",
    response_model=BasicResponse
)
def normalize_assessment(
    assessment_id: str
):

    assessment_dir = (
        StorageService.ensure_assessment_exists(
            assessment_id
        )
    )

    question_input = (
        assessment_dir /
        "question_paper.pdf"
    )

    answer_input = (
        assessment_dir /
        "answer_sheet.pdf"
    )

    question_output = (
        assessment_dir /
        "question_paper_normalized.pdf"
    )

    answer_output = (
        assessment_dir /
        "answer_sheet_normalized.pdf"
    )

    PDFService.normalize_pdf(
        str(question_input),
        str(question_output)
    )

    PDFService.normalize_pdf(
        str(answer_input),
        str(answer_output)
    )

    return BasicResponse(

        assessment_id=assessment_id,

        status=AssessmentStatus.NORMALIZED,

        message=(
            "Assessment normalized successfully"
        )
    )


@router.post(
    "/{assessment_id}/ocr",
    response_model=OCRResponse
)
def run_ocr(
    assessment_id: str
):

    assessment_dir = (
        StorageService.ensure_assessment_exists(
            assessment_id
        )
    )

    question_pdf = (
        assessment_dir /
        "question_paper_normalized.pdf"
    )

    answer_pdf = (
        assessment_dir /
        "answer_sheet_normalized.pdf"
    )

    if not question_pdf.exists():

        question_pdf = (
            assessment_dir /
            "question_paper.pdf"
        )

    if not answer_pdf.exists():

        answer_pdf = (
            assessment_dir /
            "answer_sheet.pdf"
        )

    question_text = (
        OCRService.process_pdf(
            str(question_pdf)
        )
    )

    answer_text = (
        OCRService.process_pdf(
            str(answer_pdf)
        )
    )

    StorageService.save_text(

        assessment_dir /
        "question_ocr.txt",

        question_text
    )

    StorageService.save_text(

        assessment_dir /
        "answer_ocr.txt",

        answer_text
    )

    return OCRResponse(

        assessment_id=assessment_id,

        status=AssessmentStatus.OCR_COMPLETED,

        message=(
            "OCR completed successfully"
        ),

        data=OCRData(

            question_paper_characters=
            len(question_text),

            answer_sheet_characters=
            len(answer_text)
        )
    )


@router.post(
    "/{assessment_id}/extract",
    response_model=ExtractResponse
)
def extract_structure(
    assessment_id: str
):

    assessment_dir = (
        StorageService.ensure_assessment_exists(
            assessment_id
        )
    )

    question_text = (
        StorageService.load_text(

            assessment_dir /
            "question_ocr.txt"
        )
    )

    questions = (
        ExtractionService.extract_questions(
            question_text
        )
    )

    if not questions:

        raise HTTPException(

            status_code=422,

            detail=(
                "No valid questions could be extracted"
            )
        )

    serialized = [

        question.model_dump()

        for question in questions
    ]

    StorageService.save_json(

        assessment_dir /
        "questions.json",

        serialized
    )

    return ExtractResponse(

        assessment_id=assessment_id,

        status=AssessmentStatus.EXTRACTED,

        message=(
            "Structure extracted successfully"
        ),

        data=ExtractResponseData(
            questions=questions
        )
    )


@router.post(
    "/{assessment_id}/map",
    response_model=MapResponse
)
def map_assessment_answers(
    assessment_id: str
):

    assessment_dir = (
        StorageService.ensure_assessment_exists(
            assessment_id
        )
    )

    question_data = (
        StorageService.load_json(

            assessment_dir /
            "questions.json"
        )
    )

    if not question_data:

        raise HTTPException(

            status_code=400,

            detail=(
                "Questions have not been extracted yet"
            )
        )

    answer_text = (
        StorageService.load_text(

            assessment_dir /
            "answer_ocr.txt"
        )
    )

    from app.models.schemas import (
        ExtractedQuestion
    )

    questions = [

        ExtractedQuestion(**item)

        for item in question_data
    ]

    answers = (
        AnswerExtractionService.extract_answers(
            answer_text
        )
    )

    mapped_answers, debug = (
        MappingService.map_answers(

            questions,
            answers
        )
    )

    serialized = [

        item.model_dump()

        for item in mapped_answers
    ]

    StorageService.save_json(

        assessment_dir /
        "mapped_answers.json",

        {
            "mapped_answers":
            serialized,

            "debug":
            debug
        }
    )

    return MapResponse(

        assessment_id=assessment_id,

        status=AssessmentStatus.MAPPED,

        message=(
            "Answer mapping completed"
        ),

        data=MapResponseData(

            mapped_answers=
            mapped_answers,

            debug=MappingDebug(
                **debug
            )
        )
    )