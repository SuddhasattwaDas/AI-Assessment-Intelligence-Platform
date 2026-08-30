import json
import re
from pathlib import Path


class ExtractionService:

    def extract_questions(self, assessment_id: str, assessment_path: Path):
        """
        Extract structured questions from OCR result.
        """

        ocr_file = assessment_path / "ocr_result.json"

        if not ocr_file.exists():
            raise FileNotFoundError(
                "OCR result not found. Please run OCR first."
            )

        with open(ocr_file, "r", encoding="utf-8") as file:
            ocr_data = json.load(file)

        question_paper_text = ocr_data.get(
            "question_paper_text",
            ""
        )

        questions = self._extract_questions(
            question_paper_text
        )

        result = {
            "assessment_id": assessment_id,
            "status": "extraction_completed",
            "total_questions": len(questions),
            "questions": questions
        }

        output_file = assessment_path / "extraction_result.json"

        with open(
            output_file,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                result,
                file,
                indent=4,
                ensure_ascii=False
            )

        return result

    def _extract_questions(self, text: str):
        """
        Extract questions based on question number patterns.
        """

        questions = []

        pattern = r"(?m)^\s*(\d+)\.\s+"

        matches = list(
            re.finditer(pattern, text)
        )

        for index, match in enumerate(matches):

            question_number = int(
                match.group(1)
            )

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(text)

            question_text = text[start:end].strip()

            if not question_text:
                continue

            question_text = self._clean_question(
                question_text
            )

            questions.append(
                {
                    "question_number": question_number,
                    "question": question_text
                }
            )

        return questions

    def _clean_question(
        self,
        text: str
    ):

        lines = []

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            if (
                "Class 12 Biology" in line
                or "Page " in line
            ):
                continue

            lines.append(line)

        return "\n".join(lines)


# IMPORTANT
# This object is what main.py imports.

extraction_service = ExtractionService()