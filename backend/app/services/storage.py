import json
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile, HTTPException

from app.core.config import settings


class StorageService:

    def __init__(self):
        self.base_dir = Path(settings.assessments_dir)

        self.base_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def create_assessment(
        self,
        question_paper: UploadFile,
        answer_sheet: UploadFile
    ) -> dict:

        assessment_id = str(uuid4())

        assessment_dir = (
            self.base_dir / assessment_id
        )

        assessment_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        question_filename = (
            question_paper.filename
            or "question_paper.pdf"
        )

        answer_filename = (
            answer_sheet.filename
            or "answer_sheet.pdf"
        )

        question_path = (
            assessment_dir / question_filename
        )

        answer_path = (
            assessment_dir / answer_filename
        )

        with question_path.open("wb") as buffer:
            shutil.copyfileobj(
                question_paper.file,
                buffer
            )

        with answer_path.open("wb") as buffer:
            shutil.copyfileobj(
                answer_sheet.file,
                buffer
            )

        metadata = {
            "assessment_id": assessment_id,
            "status": "uploaded",

            "question_paper": {
                "filename": question_filename,
                "path": str(question_path)
            },

            "answer_sheet": {
                "filename": answer_filename,
                "path": str(answer_path)
            }
        }

        self.save_json(
            assessment_id,
            "assessment.json",
            metadata
        )

        return metadata

    def get_assessment_dir(
        self,
        assessment_id: str
    ) -> Path:

        assessment_dir = (
            self.base_dir / assessment_id
        )

        if not assessment_dir.exists():
            raise HTTPException(
                status_code=404,
                detail="Assessment not found"
            )

        return assessment_dir

    def get_assessment(
        self,
        assessment_id: str
    ) -> dict:

        assessment_dir = self.get_assessment_dir(
            assessment_id
        )

        metadata_path = (
            assessment_dir / "assessment.json"
        )

        if not metadata_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Assessment metadata not found"
            )

        with metadata_path.open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def save_json(
        self,
        assessment_id: str,
        filename: str,
        data: dict
    ) -> Path:

        assessment_dir = self.get_assessment_dir(
            assessment_id
        )

        file_path = (
            assessment_dir / filename
        )

        with file_path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

        return file_path

    def load_json(
        self,
        assessment_id: str,
        filename: str
    ) -> dict:

        assessment_dir = self.get_assessment_dir(
            assessment_id
        )

        file_path = (
            assessment_dir / filename
        )

        if not file_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"{filename} not found"
            )

        with file_path.open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def update_assessment_status(
        self,
        assessment_id: str,
        status: str
    ) -> dict:

        assessment = self.get_assessment(
            assessment_id
        )

        assessment["status"] = status

        self.save_json(
            assessment_id,
            "assessment.json",
            assessment
        )

        return assessment


storage_service = StorageService()