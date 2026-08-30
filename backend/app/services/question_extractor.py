import re
from typing import List, Optional

from app.schemas.question import (
    ExtractedQuestion,
    QuestionExtractionResult,
)


class QuestionExtractionService:

    QUESTION_PATTERN = re.compile(
        r"""
        (?:
            ^|
            \n
        )
        \s*
        (
            Q\s*\d+
            (?:\s*\([a-zA-Z0-9]+\))?
        )
        [\.\:\)\|\-]*
        """,
        re.VERBOSE | re.IGNORECASE,
    )

    SECTION_PATTERN = re.compile(
        r"""
        ^
        \s*
        (Section\s+[A-Z]|Part\s+[A-Z])
        (.*)
        $
        """,
        re.IGNORECASE | re.MULTILINE | re.VERBOSE,
    )

    MARKS_PATTERN = re.compile(
        r"""
        (?:
            \(\s*(\d+(?:\.\d+)?)\s*marks?\s*\)
            |
            \(\s*(\d+(?:\.\d+)?)\s*\)
            |
            (\d+(?:\.\d+)?)\s*marks?
        )
        """,
        re.IGNORECASE | re.VERBOSE,
    )

    def extract_questions(
        self,
        raw_text: str,
    ) -> QuestionExtractionResult:

        if not raw_text or not raw_text.strip():
            return QuestionExtractionResult()

        normalized_text = self._normalize_text(raw_text)

        assessment_title = self._extract_title(normalized_text)

        subject = self._extract_subject(normalized_text)

        question_matches = list(
            self.QUESTION_PATTERN.finditer(normalized_text)
        )

        if not question_matches:
            return QuestionExtractionResult(
                assessment_title=assessment_title,
                subject=subject,
                total_questions=0,
                questions=[],
                unmapped_content=[normalized_text],
            )

        questions: List[ExtractedQuestion] = []

        first_question_position = question_matches[0].start()

        pre_question_content = normalized_text[
            :first_question_position
        ].strip()

        current_section = None

        for index, match in enumerate(question_matches):

            question_number = self._normalize_question_number(
                match.group(1)
            )

            start_position = match.end()

            if index + 1 < len(question_matches):
                end_position = question_matches[index + 1].start()
            else:
                end_position = len(normalized_text)

            question_block = normalized_text[
                start_position:end_position
            ].strip()

            section = self._find_section_before_position(
                normalized_text,
                match.start(),
            )

            if section:
                current_section = section

            marks = self._extract_marks(question_block)

            question_type = self._detect_question_type(
                question_block
            )

            has_or_choice = self._detect_or_choice(
                question_block
            )

            cleaned_question_text = self._clean_question_text(
                question_block
            )

            confidence = self._calculate_confidence(
                question_number=question_number,
                question_text=cleaned_question_text,
            )

            question = ExtractedQuestion(
                question_number=question_number,
                question_text=cleaned_question_text,
                section=current_section,
                marks=marks,
                question_type=question_type,
                has_or_choice=has_or_choice,
                parent_question=None,
                source_pages=[],
                confidence=confidence,
                extraction_method="regex",
                notes=None,
            )

            questions.append(question)

        return QuestionExtractionResult(
            assessment_title=assessment_title,
            subject=subject,
            total_questions=len(questions),
            questions=questions,
            unmapped_content=(
                [pre_question_content]
                if pre_question_content
                else []
            ),
        )

    def _normalize_text(
        self,
        text: str,
    ) -> str:

        text = text.replace("\r\n", "\n")

        text = text.replace("\r", "\n")

        text = re.sub(
            r"[ \t]+",
            " ",
            text,
        )

        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text,
        )

        return text.strip()

    def _normalize_question_number(
        self,
        value: str,
    ) -> str:

        value = value.upper()

        value = re.sub(
            r"\s+",
            "",
            value,
        )

        value = value.replace("|", "")

        return value

    def _extract_title(
        self,
        text: str,
    ) -> Optional[str]:

        lines = [
            line.strip()
            for line in text.split("\n")
            if line.strip()
        ]

        if not lines:
            return None

        for line in lines[:5]:

            if re.search(
                r"(exam|examination|assessment|test|question paper)",
                line,
                re.IGNORECASE,
            ):
                return line

        return lines[0] if lines else None

    def _extract_subject(
        self,
        text: str,
    ) -> Optional[str]:

        subjects = [
            "Biology",
            "Physics",
            "Chemistry",
            "Mathematics",
            "Maths",
            "English",
            "Computer Science",
            "History",
            "Geography",
            "Economics",
            "Political Science",
        ]

        for subject in subjects:

            if re.search(
                rf"\b{re.escape(subject)}\b",
                text,
                re.IGNORECASE,
            ):
                return subject

        return None

    def _find_section_before_position(
        self,
        text: str,
        position: int,
    ) -> Optional[str]:

        previous_text = text[:position]

        matches = list(
            self.SECTION_PATTERN.finditer(
                previous_text
            )
        )

        if not matches:
            return None

        last_match = matches[-1]

        return last_match.group(1).strip()

    def _extract_marks(
        self,
        question_text: str,
    ) -> Optional[float]:

        match = self.MARKS_PATTERN.search(
            question_text
        )

        if not match:
            return None

        for group in match.groups():

            if group is not None:
                try:
                    return float(group)
                except ValueError:
                    return None

        return None

    def _detect_question_type(
        self,
        question_text: str,
    ) -> str:

        text = question_text.lower()

        if any(
            keyword in text
            for keyword in [
                "draw",
                "diagram",
                "labelled diagram",
                "illustrate",
                "sketch",
            ]
        ):
            return "diagram"

        if re.search(
            r"\([a-d]\)",
            text,
        ):
            return "mcq"

        if any(
            keyword in text
            for keyword in [
                "explain",
                "describe",
                "discuss",
                "compare",
                "differentiate",
                "elaborate",
            ]
        ):
            return "long_answer"

        if any(
            keyword in text
            for keyword in [
                "define",
                "state",
                "name",
                "what is",
                "write",
                "give",
            ]
        ):
            return "short_answer"

        return "unknown"

    def _detect_or_choice(
        self,
        question_text: str,
    ) -> bool:

        return bool(
            re.search(
                r"\bOR\b",
                question_text,
                re.IGNORECASE,
            )
        )

    def _clean_question_text(
        self,
        question_text: str,
    ) -> Optional[str]:

        if not question_text:
            return None

        cleaned = re.sub(
            r"\(\s*\d+(?:\.\d+)?\s*marks?\s*\)",
            "",
            question_text,
            flags=re.IGNORECASE,
        )

        cleaned = re.sub(
            r"\(\s*\d+(?:\.\d+)?\s*\)",
            "",
            cleaned,
        )

        cleaned = re.sub(
            r"\s+",
            " ",
            cleaned,
        )

        cleaned = cleaned.strip(
            " .:-|"
        )

        return cleaned or None

    def _calculate_confidence(
        self,
        question_number: str,
        question_text: Optional[str],
    ) -> float:

        confidence = 0.5

        if question_number:
            confidence += 0.25

        if question_text:
            confidence += 0.25

        return min(
            round(confidence, 2),
            1.0,
        )


question_extraction_service = QuestionExtractionService()