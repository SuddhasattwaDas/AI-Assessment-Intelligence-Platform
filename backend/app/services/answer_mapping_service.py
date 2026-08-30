import json
import re
from pathlib import Path


class AnswerMappingService:

    def clean_answer_text(
        self,
        text: str
    ) -> str:

        text = text.strip()

        # Remove page headers
        text = re.sub(
            r"Class\s+\d+.*?Examination.*",
            "",
            text,
            flags=re.IGNORECASE
        )

        # Remove page numbers
        text = re.sub(
            r"Page\s+\d+\s+of\s+\d+",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text
        )

        return text.strip()

    def extract_answers(
        self,
        answer_text: str
    ) -> dict:

        """
        Extract answers using question numbers.

        Expected formats:

        1. Answer text
        1) Answer text
        Q1 Answer text
        Ans 1: Answer text
        """

        answer_text = self.clean_answer_text(
            answer_text
        )

        patterns = [
            r"(?:^|\n)\s*(\d{1,3})[\.\)]\s*",
            r"(?:^|\n)\s*Q(?:uestion)?\.?\s*(\d{1,3})[\.\):]?\s*",
            r"(?:^|\n)\s*Ans(?:wer)?\.?\s*(\d{1,3})[\.\):]?\s*",
        ]

        combined_pattern = re.compile(
            "|".join(
                f"(?:{pattern})"
                for pattern in patterns
            ),
            re.IGNORECASE
        )

        matches = list(
            combined_pattern.finditer(
                answer_text
            )
        )

        answers = {}

        for index, match in enumerate(matches):

            groups = match.groups()

            question_number = None

            for group in groups:

                if group is not None:
                    question_number = int(group)
                    break

            if question_number is None:
                continue

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(answer_text)

            answer = answer_text[start:end].strip()

            answer = self.clean_single_answer(
                answer
            )

            if answer:
                answers[
                    question_number
                ] = answer

        return answers

    def clean_single_answer(
        self,
        answer: str
    ) -> str:

        answer = re.sub(
            r"\n{3,}",
            "\n\n",
            answer
        )

        answer = answer.strip()

        return answer

    def calculate_confidence(
        self,
        answer: str | None
    ) -> float:

        if not answer:
            return 0.0

        length = len(
            answer.strip()
        )

        if length < 3:
            return 0.3

        if length < 10:
            return 0.5

        if length < 30:
            return 0.7

        return 0.9

    def map_answers(
        self,
        questions: list[dict],
        extracted_answers: dict
    ) -> list[dict]:

        mapped_answers = []

        for question in questions:

            question_number = (
                question[
                    "question_number"
                ]
            )

            answer = extracted_answers.get(
                question_number
            )

            answer_found = (
                answer is not None
                and len(answer.strip()) > 0
            )

            confidence = (
                self.calculate_confidence(answer)
                if answer_found
                else 0.0
            )

            mapped_answers.append(
                {
                    "question_number": question_number,
                    "question": question[
                        "question"
                    ],
                    "mapped_answer": answer,
                    "answer_found": answer_found,
                    "confidence": confidence
                }
            )

        return mapped_answers

    def save_mapping(
        self,
        assessment_dir: Path,
        mapped_answers: list[dict]
    ) -> Path:

        output_path = (
            assessment_dir /
            "mapping_result.json"
        )

        data = {
            "total_questions": len(
                mapped_answers
            ),
            "mapped_answers": mapped_answers
        }

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=2,
                ensure_ascii=False
            )

        return output_path

    def load_mapping(
        self,
        assessment_dir: Path
    ) -> dict:

        file_path = (
            assessment_dir /
            "mapping_result.json"
        )

        if not file_path.exists():

            raise FileNotFoundError(
                "Mapping result not found."
            )

        with open(
            file_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)