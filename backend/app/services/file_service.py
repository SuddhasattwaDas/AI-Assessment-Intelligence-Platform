from pathlib import Path
import shutil
from fastapi import UploadFile


BASE_STORAGE_PATH = Path("storage/assessments")


async def save_uploaded_file(
    assessment_id: str,
    upload_file: UploadFile,
    file_type: str
) -> str:

    assessment_folder = BASE_STORAGE_PATH / assessment_id
    assessment_folder.mkdir(parents=True, exist_ok=True)

    extension = Path(upload_file.filename).suffix.lower()

    file_path = assessment_folder / f"{file_type}{extension}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)

    return str(file_path)