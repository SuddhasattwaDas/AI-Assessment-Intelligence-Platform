import os
import shutil
import tempfile

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException
)

from app.services.pdf_service import (
    extract_text_from_pdf
)

from app.services.assessment_service import (
    assessment_service
)


router = APIRouter(
    prefix="/ocr",
    tags=["OCR"]
)


@router.post("/extract-pdf")
async def extract_pdf_text(
    file: UploadFile = File(...)
):

    if not file.filename.lower().endswith(
        ".pdf"
    ):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    temp_file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".pdf"
    )

    try:

        with temp_file as buffer:

            shutil.copyfileobj(
                file.file,
                buffer
            )

        text = extract_text_from_pdf(
            temp_file.name
        )

        return {
            "success": True,
            "filename": file.filename,
            "text": text
        }

    finally:

        if os.path.exists(
            temp_file.name
        ):

            os.remove(
                temp_file.name
            )