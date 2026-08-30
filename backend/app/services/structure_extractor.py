import re
from collections import defaultdict

from app.domain.question import Question
from app.domain.answer import Answer


class StructureExtractor:
    """
    Converts OCR extraction results into structured
    questions and answers.

    Current implementation:
    - Groups OCR text by page
    - Detects possible question/answer numbers
    - Builds text sections
    - Associates page numbers
    - Preserves visual regions for future VLM processing

    Future implementation:
    - VLM-based layout understanding
    - Multi-column detection
    - Handwritten answer boundary detection
    - Diagram-to-question association
    - Cross-page answer continuation
    """

    QUESTION_PATTERNS = [
        r"^\s*(\d+)\.",
        r"^\s*(\d+)\)",
        r"^\s*Q(?:uestion)?\.?\s*(\d+)",
        r"^\s*(\d+)\s+",
    ]

    ANSWER_PATTERNS = [
        r"^\s*(\d+)\.",
        r"^\s*(\d+)\)",
        r"^\s*Ans(?:wer)?\.?\s*(\d+)",
    ]

    def extract_questions(
        self,
        ocr_results: list,
        visual_regions: list,
    ) -> list[Question]:

        blocks_by_page = self._group_blocks_by_page(
            ocr_results
        )

        questions: list[Question] = []

        current_question = None

        for page_number in sorted(
            blocks_by_page.keys()
        ):

            blocks = blocks_by_page[
                page_number
            ]

            sorted_blocks = sorted(
                blocks,
                key=self._block_sort_key,
            )

            for block in sorted_blocks:

                text = self._get_block_text(
                    block
                )

                if not text:
                    continue

                question_number = (
                    self._detect_number(
                        text,
                        self.QUESTION_PATTERNS,
                    )
                )

                if question_number is not None:

                    if current_question is not None:

                        questions.append(
                            current_question
                        )

                    current_question = Question(
                        question_number=question_number,
                        text=text,
                        page_numbers=[
                            page_number
                        ],
                    )

                elif current_question is not None:

                    current_question.text += (
                        " " + text
                    )

                    if (
                        page_number
                        not in current_question.page_numbers
                    ):

                        current_question.page_numbers.append(
                            page_number
                        )

        if current_question is not None:

            questions.append(
                current_question
            )

        self._associate_visual_regions(
            items=questions,
            visual_regions=visual_regions,
        )

        return questions

    def extract_answers(
        self,
        ocr_results: list,
        visual_regions: list,
    ) -> list[Answer]:

        blocks_by_page = self._group_blocks_by_page(
            ocr_results
        )

        answers: list[Answer] = []

        current_answer = None

        answer_counter = 1

        for page_number in sorted(
            blocks_by_page.keys()
        ):

            blocks = blocks_by_page[
                page_number
            ]

            sorted_blocks = sorted(
                blocks,
                key=self._block_sort_key,
            )

            for block in sorted_blocks:

                text = self._get_block_text(
                    block
                )

                if not text:
                    continue

                answer_number = (
                    self._detect_number(
                        text,
                        self.ANSWER_PATTERNS,
                    )
                )

                if answer_number is not None:

                    if current_answer is not None:

                        answers.append(
                            current_answer
                        )

                    current_answer = Answer(
                        answer_number=answer_number,
                        text=text,
                        page_numbers=[
                            page_number
                        ],
                    )

                else:

                    if current_answer is None:

                        current_answer = Answer(
                            answer_number=str(
                                answer_counter
                            ),
                            text=text,
                            page_numbers=[
                                page_number
                            ],
                        )

                    else:

                        current_answer.text += (
                            " " + text
                        )

                        if (
                            page_number
                            not in current_answer.page_numbers
                        ):

                            current_answer.page_numbers.append(
                                page_number
                            )

            answer_counter += 1

        if current_answer is not None:

            answers.append(
                current_answer
            )

        self._associate_visual_regions(
            items=answers,
            visual_regions=visual_regions,
        )

        return answers

    def _group_blocks_by_page(
        self,
        ocr_results: list,
    ) -> dict[int, list]:

        grouped = defaultdict(list)

        for page_result in ocr_results:

            page_number = self._get_value(
                page_result,
                "page_number",
            )

            text_blocks = self._get_value(
                page_result,
                "text_blocks",
                [],
            )

            if page_number is None:
                continue

            grouped[page_number].extend(
                text_blocks
            )

        return grouped

    def _detect_number(
        self,
        text: str,
        patterns: list[str],
    ) -> str | None:

        for pattern in patterns:

            match = re.match(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

            if match:

                return match.group(1)

        return None

    def _associate_visual_regions(
        self,
        items: list,
        visual_regions: list,
    ) -> None:

        for item in items:

            for region in visual_regions:

                page_number = self._get_value(
                    region,
                    "page_number",
                )

                region_id = self._get_value(
                    region,
                    "id",
                )

                if (
                    page_number
                    in item.page_numbers
                ):

                    if region_id:

                        item.visual_region_ids.append(
                            region_id
                        )

    def _block_sort_key(
        self,
        block,
    ):

        bbox = self._get_value(
            block,
            "bbox",
        )

        if bbox is None:
            return (
                0,
                0,
            )

        if isinstance(
            bbox,
            dict,
        ):

            return (
                bbox.get("y", 0),
                bbox.get("x", 0),
            )

        if isinstance(
            bbox,
            (list, tuple),
        ) and len(bbox) >= 2:

            return (
                bbox[1],
                bbox[0],
            )

        return (
            0,
            0,
        )

    def _get_block_text(
        self,
        block,
    ) -> str:

        text = self._get_value(
            block,
            "text",
            "",
        )

        return str(
            text
        ).strip()

    def _get_value(
        self,
        obj,
        key: str,
        default=None,
    ):

        if isinstance(
            obj,
            dict,
        ):

            return obj.get(
                key,
                default,
            )

        return getattr(
            obj,
            key,
            default,
        )


structure_extractor = StructureExtractor()