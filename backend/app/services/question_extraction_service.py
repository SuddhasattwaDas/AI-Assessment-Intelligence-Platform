import re
from typing import List, Optional, Tuple

from app.schemas.extraction import (
    ExtractedQuestion,
    QuestionExtractionResponse,
    QuestionOption,
    UnmappedContent,
)


class QuestionExtractionService:

    # ============================================================
    # QUESTION NUMBER PATTERNS
    # Supports:
    #
    # Q1
    # Q 1
    # Question 1
    # 1.
    # 1)
    # ============================================================

    QUESTION_PATTERN = re.compile(
        r"""
        (?:
            \bQ(?:uestion)?\s*[-.]?\s*
            |
            (?<![A-Za-z0-9])
        )
        (?P<number>\d{1,3})
        (?:
            \s*[\.\):\-]
            |
            (?=\s)
        )
        """,
        re.IGNORECASE | re.VERBOSE,
    )

    # ============================================================
    # SUB-QUESTION PATTERNS
    # Supports:
    # (a) (b) (c)
    # a) b) c)
    # (i) (ii) (iii)
    # ============================================================

    SUB_QUESTION_PATTERNS = [
        re.compile(r"^\s*\(\s*([a-z])\s*\)\s+", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\s*([a-z])[\.\)]\s+", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\s*\(\s*([ivx]+)\s*\)\s+", re.IGNORECASE | re.MULTILINE),
    ]

    # ============================================================
    # INTERNAL CHOICE PATTERNS
    # ============================================================

    OR_PATTERNS = [
        re.compile(r"\bOR\b", re.IGNORECASE),
        re.compile(r"\bor\b"),
        re.compile(r"\(?\s*or\s*\)?"),
    ]

    # ============================================================
    # SECTION DETECTION
    # ============================================================

    SECTION_PATTERN = re.compile(
        r"""
        ^\s*
        (?:
            Section\s*[A-Z0-9]+
            |
            Part\s*[A-Z0-9]+
            |
            SECTION\s*[A-Z0-9]+
        )
        .*$
        """,
        re.IGNORECASE | re.VERBOSE,
    )

    # ============================================================
    # MARKS PATTERNS
    # ============================================================

    MARKS_PATTERNS = [
        re.compile(
            r"\(\s*(\d+(?:\.\d+)?)\s*(?:marks?|m)?\s*\)",
            re.IGNORECASE,
        ),
        re.compile(
            r"\[\s*(\d+(?:\.\d+)?)\s*(?:marks?|m)?\s*\]",
            re.IGNORECASE,
        ),
        re.compile(
            r"(\d+(?:\.\d+)?)\s*marks?\b",
            re.IGNORECASE,
        ),
    ]

    # ============================================================
    # MCQ OPTION PATTERN
    # ============================================================

    OPTION_PATTERN = re.compile(
        r"""
        ^\s*
        [\(\[]?
        (?P<label>[A-Da-d])
        [\)\].:]
        \s*
        (?P<text>.+?)
        \s*$
        """,
        re.VERBOSE,
    )

    # ============================================================
    # MAIN EXTRACTION FUNCTION
    # ============================================================

    def extract_questions(
        self,
        raw_text: str,
    ) -> QuestionExtractionResponse:

        raw_text = self._normalize_text(raw_text)

        assessment_title = self._extract_title(raw_text)

        subject = self._extract_subject(raw_text)

        sections = self._split_into_sections(raw_text)

        questions: List[ExtractedQuestion] = []

        unparsed_content: List[UnmappedContent] = []

        for section_name, section_text in sections:

            extracted, leftover = self._extract_questions_from_section(
                section_text=section_text,
                section_name=section_name,
            )

            questions.extend(extracted)

            if leftover:
                unparsed_content.append(
                    UnmappedContent(
                        content=leftover,
                        reason="Content could not be confidently assigned to a question.",
                        source_pages=[],
                    )
                )

        questions = self._remove_duplicate_questions(questions)

        low_confidence_count = sum(
            1
            for question in questions
            if question.confidence < 0.70
        )

        return QuestionExtractionResponse(
            assessment_title=assessment_title,
            subject=subject,
            total_questions=len(questions),
            questions=questions,
            unparsed_content=unparsed_content,
            extracted_count=len(questions),
            low_confidence_count=low_confidence_count,
        )

    # ============================================================
    # TEXT NORMALIZATION
    # ============================================================

    def _normalize_text(self, text: str) -> str:

        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        # Normalize repeated spaces
        text = re.sub(r"[ \t]+", " ", text)

        # Too many empty lines -> maximum 2
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    # ============================================================
    # TITLE EXTRACTION
    # ============================================================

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

        # Check first few lines for likely exam title
        for line in lines[:8]:

            lowered = line.lower()

            keywords = [
                "exam",
                "examination",
                "assessment",
                "test",
                "board",
                "question paper",
            ]

            if any(keyword in lowered for keyword in keywords):
                return line

        return None

    # ============================================================
    # SUBJECT EXTRACTION
    # ============================================================

    def _extract_subject(
        self,
        text: str,
    ) -> Optional[str]:

        patterns = [
            r"Subject\s*[:\-]\s*(.+)",
            r"SUBJECT\s*[:\-]\s*(.+)",
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                text,
                re.IGNORECASE,
            )

            if match:
                return match.group(1).strip()

        known_subjects = [
            "Biology",
            "Physics",
            "Chemistry",
            "Mathematics",
            "English",
            "History",
            "Geography",
            "Computer Science",
            "Economics",
        ]

        for subject in known_subjects:

            if re.search(
                rf"\b{re.escape(subject)}\b",
                text,
                re.IGNORECASE,
            ):
                return subject

        return None

    # ============================================================
    # SECTION SPLITTING
    # ============================================================

    def _split_into_sections(
        self,
        text: str,
    ) -> List[Tuple[Optional[str], str]]:

        matches = list(
            self.SECTION_PATTERN.finditer(
                text
            )
        )

        # No sections found
        if not matches:
            return [
                (
                    None,
                    text,
                )
            ]

        sections = []

        # Content before first section
        first_start = matches[0].start()

        if text[:first_start].strip():
            sections.append(
                (
                    None,
                    text[:first_start].strip(),
                )
            )

        for index, match in enumerate(matches):

            section_name = match.group().strip()

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(text)

            section_text = text[start:end].strip()

            sections.append(
                (
                    section_name,
                    section_text,
                )
            )

        return sections

    # ============================================================
    # EXTRACT QUESTIONS FROM SECTION
    # ============================================================

    def _extract_questions_from_section(
        self,
        section_text: str,
        section_name: Optional[str],
    ) -> Tuple[List[ExtractedQuestion], Optional[str]]:

        matches = list(
            self.QUESTION_PATTERN.finditer(
                section_text
            )
        )

        if not matches:

            return (
                [],
                section_text.strip() or None,
            )

        questions = []

        # Content before first detected question
        leading_content = (
            section_text[:matches[0].start()]
            .strip()
        )

        for index, match in enumerate(matches):

            question_number = (
                f"Q{match.group('number')}"
            )

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(section_text)

            question_block = (
                section_text[start:end]
                .strip()
            )

            if not question_block:
                continue

            # Check for sub-questions within this block
            sub_questions = self._extract_sub_questions(question_block)
            
            # Check for internal choice (OR)
            has_internal_choice = self._detect_internal_choice(question_block)
            
            # Build main question
            question = self._build_question(
                question_number=f"Q{match.group('number')}",
                question_block=question_block,
                section_name=section_name,
                sub_questions=sub_questions,
                has_internal_choice=has_internal_choice,
            )

            questions.append(question)

        return (
            questions,
            leading_content or None,
        )

    def _extract_sub_questions(self, question_block: str) -> List[dict]:
        """Extract sub-questions (a), (b), (c) or (i), (ii), (iii) from question block."""
        sub_questions = []
        
        for pattern in self.SUB_QUESTION_PATTERNS:
            matches = list(pattern.finditer(question_block))
            for match in matches:
                sub_questions.append({
                    "label": match.group(1),
                    "start": match.start(),
                    "end": match.end(),
                    "text": question_block[match.end():].split("\n")[0].strip() if match.end() < len(question_block) else ""
                })
        
        return sub_questions

    def _detect_internal_choice(self, question_block: str) -> bool:
        """Detect if question has internal choice (OR)."""
        for pattern in self.OR_PATTERNS:
            if pattern.search(question_block):
                return True
        return False

    # ============================================================
    # BUILD QUESTION OBJECT
    # ============================================================

    def _build_question(
        self,
        question_number: str,
        question_block: str,
        section_name: Optional[str],
        sub_questions: List[dict] = None,
        has_internal_choice: bool = False,
    ) -> ExtractedQuestion:

        marks = self._extract_marks(
            question_block
        )

        cleaned_block = self._remove_marks(
            question_block
        )

        options = self._extract_options(
            cleaned_block
        )

        question_text = self._extract_question_text(
            cleaned_block,
            options,
        )

        question_type = self._detect_question_type(
            question_text=question_text,
            options=options,
            section_name=section_name,
        )

        # Override type if internal choice detected
        if has_internal_choice:
            question_type = "internal_choice"

        confidence = self._calculate_confidence(
            question_text=question_text,
            question_type=question_type,
            options=options,
        )

        notes = None

        if confidence < 0.70:
            notes = (
                "Low confidence extraction. "
                "OCR or AI verification may be required."
            )

        return ExtractedQuestion(
            question_number=question_number,
            question_text=question_text,
            section=section_name,
            marks=marks,
            question_type=question_type,
            options=options,
            confidence=confidence,
            extraction_method="regex",
            status="extracted",
            notes=notes,
        )

    # ============================================================
    # MARK EXTRACTION
    # ============================================================

    def _extract_marks(
        self,
        text: str,
    ) -> Optional[float]:

        for pattern in self.MARKS_PATTERNS:

            match = pattern.search(text)

            if match:

                try:
                    return float(
                        match.group(1)
                    )

                except ValueError:
                    pass

        return None

    def _remove_marks(
        self,
        text: str,
    ) -> str:

        for pattern in self.MARKS_PATTERNS:

            text = pattern.sub(
                "",
                text,
            )

        return text.strip()

    # ============================================================
    # OPTION EXTRACTION
    # ============================================================

    def _extract_options(
        self,
        text: str,
    ) -> List[QuestionOption]:

        options = []

        lines = text.split("\n")

        for line in lines:

            match = self.OPTION_PATTERN.match(
                line
            )

            if match:

                label = (
                    match.group("label")
                    .upper()
                )

                option_text = (
                    match.group("text")
                    .strip()
                )

                options.append(
                    QuestionOption(
                        label=label,
                        text=option_text,
                    )
                )

        return options

    # ============================================================
    # QUESTION TEXT EXTRACTION
    # ============================================================

    def _extract_question_text(
        self,
        text: str,
        options: List[QuestionOption],
    ) -> str:

        lines = []

        for line in text.split("\n"):

            stripped = line.strip()

            if not stripped:
                continue

            # Skip MCQ option lines
            if self.OPTION_PATTERN.match(
                stripped
            ):
                continue

            lines.append(stripped)

        return "\n".join(
            lines
        ).strip()

    # ============================================================
    # QUESTION TYPE DETECTION
    # ============================================================

    def _detect_question_type(
        self,
        question_text: str,
        options: List[QuestionOption],
        section_name: Optional[str],
    ) -> str:

        combined_text = (
            f"{question_text} {section_name or ''}"
        ).lower()

        # MCQ
        if len(options) >= 2:
            return "mcq"

        # Diagram
        diagram_keywords = [
            "draw",
            "diagram",
            "label",
            "labelled",
            "illustrate",
            "sketch",
        ]

        if any(
            keyword in combined_text
            for keyword in diagram_keywords
        ):
            return "diagram"

        # Assertion / Reason
        assertion_keywords = [
            "assertion",
            "reason",
            "statement i",
            "statement ii",
        ]

        if any(
            keyword in combined_text
            for keyword in assertion_keywords
        ):
            return "assertion_reason"

        # Case study
        case_keywords = [
            "case study",
            "read the following",
            "based on the passage",
            "case-based",
        ]

        if any(
            keyword in combined_text
            for keyword in case_keywords
        ):
            return "case_study"

        # Long answer
        long_answer_keywords = [
            "explain",
            "describe",
            "discuss",
            "elaborate",
            "compare",
            "differentiate",
        ]

        if any(
            keyword in combined_text
            for keyword in long_answer_keywords
        ):
            return "long_answer"

        # Short answer
        short_answer_keywords = [
            "define",
            "what is",
            "state",
            "name",
            "identify",
            "give",
            "list",
        ]

        if any(
            keyword in combined_text
            for keyword in short_answer_keywords
        ):
            return "short_answer"

        return "unknown"

    # ============================================================
    # CONFIDENCE
    # ============================================================

    def _calculate_confidence(
        self,
        question_text: str,
        question_type: str,
        options: List[QuestionOption],
    ) -> float:

        score = 0.50

        if question_text:
            score += 0.25

        if len(question_text) > 15:
            score += 0.10

        if question_type != "unknown":
            score += 0.10

        if len(options) >= 2:
            score += 0.05

        return round(
            min(score, 0.99),
            2,
        )

    # ============================================================
    # REMOVE DUPLICATES
    # ============================================================

    def _remove_duplicate_questions(
        self,
        questions: List[ExtractedQuestion],
    ) -> List[ExtractedQuestion]:

        seen = set()

        unique_questions = []

        for question in questions:

            if (
                question.question_number
                in seen
            ):
                continue

            seen.add(
                question.question_number
            )

            unique_questions.append(
                question
            )

        return unique_questions


# ============================================================
# SINGLETON INSTANCE
# ============================================================

question_extraction_service = (
    QuestionExtractionService()
)