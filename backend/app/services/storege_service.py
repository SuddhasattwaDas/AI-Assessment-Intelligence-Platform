from pathlib import Path
from typing import Optional
import shutil

from fastapi import UploadFile


class StorageService:
    def __init__(self, base_dir: str = "storage"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def get_assessment_dir(self, assessment_id: str) -> Path:
        """
        Return the directory for a specific assessment.
        Creates it if it does not already exist.
        """

        assessment_dir = self.base_dir / assessment_id
        assessment_dir.mkdir(parents=True, exist_ok=True)

        return assessment_dir

    async def save_upload_file(
        self,
        assessment_id: str,
        file: UploadFile,
        file_name: Optional[str] = None,
    ) -> Path:
        """
        Save an uploaded file inside the assessment directory.
        """

        assessment_dir = self.get_assessment_dir(assessment_id)

        if file_name is None:
            file_name = file.filename

        file_path = assessment_dir / file_name

        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return file_path

    def get_file_path(
        self,
        assessment_id: str,
        file_name: str,
    ) -> Path:
        """
        Get the path of a file for a specific assessment.
        """

        return self.base_dir / assessment_id / file_name

    def file_exists(
        self,
        assessment_id: str,
        file_name: str,
    ) -> bool:
        """
        Check whether a file exists.
        """

        file_path = self.get_file_path(
            assessment_id=assessment_id,
            file_name=file_name,
        )

        return file_path.exists()

    def delete_assessment(
        self,
        assessment_id: str,
    ) -> bool:
        """
        Delete all files belonging to an assessment.
        """

        assessment_dir = self.base_dir / assessment_id

        if not assessment_dir.exists():
            return False

        shutil.rmtree(assessment_dir)

        return True


storage_service = StorageService()