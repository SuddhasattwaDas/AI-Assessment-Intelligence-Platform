import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import uuid

from app.domain.unified_document import (
    UnifiedDocument,
    PageContent,
    DocumentBlock,
    BlockType,
    BoundingBox,
)
from app.domain.hierarchical_question import (
    HierarchicalQuestion,
    QuestionType,
    QuestionOption,
    SubQuestion,
    AlternativeQuestion,
    SharedContext,
    VisualReference,
    AssessmentStructure,
    ConfidenceLevel,
    QuestionStatus,
)
from app.services.text_cleaner import clean_text


@dataclass
class QuestionCandidate:
    question_number: str
    display_number: str
    start_block_idx: int
    end_block_idx: int
    blocks: List[DocumentBlock]
    page_numbers: List[int]
    bbox: Optional[BoundingBox]
    section: Optional[str]
    section_order: int
    boundary_signals: Dict[str, float]


class QuestionBoundaryDetector:
    QUESTION_PATTERNS = [
        re.compile(r"^\s*[Qq](?:uestion)?\s*(\d{1,3})[\.\):\-]?\s*", re.IGNORECASE),
        re.compile(r"^\s*(\d{1,3})[\.\)]\s+"),
        re.compile(r"^\s*\(\s*(\d{1,3})\s*\)\s*"),
        re.compile(r"^\s*(\d{1,3})\s*[\.\-]\s*"),
    ]

    SUB_QUESTION_PATTERNS = [
        re.compile(r"^\s*\(\s*([a-z])\s*\)\s+", re.IGNORECASE),
        re.compile(r"^\s*([a-z])[\.\)]\s+", re.IGNORECASE),
        re.compile(r"^\s*\(\s*([ivx]+)\s*\)\s+", re.IGNORECASE),
    ]

    OR_PATTERNS = [
        re.compile(r"\bOR\b", re.IGNORECASE),
        re.compile(r"\bor\b"),
        re.compile(r"\(?\s*or\s*\)?"),
    ]

    MARKS_PATTERNS = [
        re.compile(r"\(\s*(\d+(?:\.\d+)?)\s*(?:marks?|m)\s*\)", re.IGNORECASE),
        re.compile(r"\[\s*(\d+(?:\.\d+)?)\s*(?:marks?|m)\s*\]", re.IGNORECASE),
        re.compile(r"(\d+(?:\.\d+)?)\s*marks?\b", re.IGNORECASE),
    ]

    SECTION_PATTERNS = [
        re.compile(r"^\s*section\s+([A-Z0-9]+)", re.IGNORECASE),
        re.compile(r"^\s*part\s+([A-Z0-9]+)", re.IGNORECASE),
    ]

    OPTION_PATTERN = re.compile(
        r"^\s*[\(\[]?([A-Da-d])[\)\]\.:]\s*(.+)$"
    )

    def __init__(self):
        self.min_question_text_length = 10

    def detect_candidates(self, document: UnifiedDocument) -> List[QuestionCandidate]:
        all_blocks = []
        page_offsets = {}
        offset = 0
        for page in document.pages:
            page_offsets[page.page_number] = offset
            all_blocks.extend(page.blocks)
            offset += len(page.blocks)

        candidates = []
        current_section = None
        section_order = 0

        for i, block in enumerate(all_blocks):
            if block.block_type == BlockType.SECTION:
                match = self._match_section(block.text)
                if match:
                    current_section = match
                    section_order += 1
                continue

            q_match = self._match_question_number(block.text)
            if q_match:
                candidate = self._build_candidate(
                    all_blocks, i, q_match, current_section, section_order
                )
                if candidate:
                    candidates.append(candidate)

        return candidates

    def _match_section(self, text: str) -> Optional[str]:
        for pattern in self.SECTION_PATTERNS:
            match = pattern.match(text.strip())
            if match:
                return match.group(1).upper()
        return None

    def _match_question_number(self, text: str) -> Optional[re.Match]:
        for pattern in self.QUESTION_PATTERNS:
            match = pattern.match(text.strip())
            if match:
                return match
        return None

    def _build_candidate(
        self,
        all_blocks: List[DocumentBlock],
        start_idx: int,
        match: re.Match,
        section: Optional[str],
        section_order: int,
    ) -> Optional[QuestionCandidate]:
        question_number = f"Q{match.group(1)}"
        display_number = match.group(1)

        start_block = all_blocks[start_idx]
        page_numbers = [start_block.page_number]

        end_idx = start_idx + 1
        for j in range(start_idx + 1, len(all_blocks)):
            next_block = all_blocks[j]
            if self._match_question_number(next_block.text):
                break
            if next_block.block_type == BlockType.SECTION:
                break
            end_idx = j + 1
            if next_block.page_number not in page_numbers:
                page_numbers.append(next_block.page_number)

        candidate_blocks = all_blocks[start_idx:end_idx]

        bbox = self._compute_bbox(candidate_blocks)
        boundary_signals = self._calculate_boundary_signals(candidate_blocks, start_block)

        return QuestionCandidate(
            question_number=question_number,
            display_number=display_number,
            start_block_idx=start_idx,
            end_block_idx=end_idx - 1,
            blocks=candidate_blocks,
            page_numbers=page_numbers,
            bbox=bbox,
            section=section,
            section_order=section_order,
            boundary_signals=boundary_signals,
        )

    def _compute_bbox(self, blocks: List[DocumentBlock]) -> Optional[BoundingBox]:
        valid_bboxes = [b.bbox for b in blocks if b.bbox]
        if not valid_bboxes:
            return None
        return BoundingBox(
            x0=min(b.x0 for b in valid_bboxes),
            y0=min(b.y0 for b in valid_bboxes),
            x1=max(b.x1 for b in valid_bboxes),
            y1=max(b.y1 for b in valid_bboxes),
            page_width=valid_bboxes[0].page_width,
            page_height=valid_bboxes[0].page_height,
        )

    def _calculate_boundary_signals(self, blocks: List[DocumentBlock], first_block: DocumentBlock) -> Dict[str, float]:
        signals = {}
        text = " ".join(b.text for b in blocks)

        signals["number_pattern"] = 1.0
        signals["has_marks"] = 1.0 if any(self._extract_marks(b.text) for b in blocks) else 0.0
        signals["has_options"] = 1.0 if any(self._is_option(b.text) for b in blocks) else 0.0
        signals["text_length"] = min(len(text) / 200, 1.0)
        signals["question_keywords"] = self._check_question_keywords(text)
        signals["sequential"] = 0.5

        return signals

    def _extract_marks(self, text: str) -> Optional[float]:
        for pattern in self.MARKS_PATTERNS:
            match = pattern.search(text)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass
        return None

    def _is_option(self, text: str) -> bool:
        return bool(self.OPTION_PATTERN.match(text.strip()))

    def _check_question_keywords(self, text: str) -> float:
        keywords = [
            "what", "which", "who", "where", "when", "why", "how",
            "define", "explain", "describe", "calculate", "solve",
            "prove", "show", "derive", "find", "determine", "state",
            "list", "name", "identify", "compare", "contrast",
            "discuss", "analyze", "evaluate", "draw", "label",
            "diagram", "illustrate", "sketch"
        ]
        text_lower = text.lower()
        count = sum(1 for kw in keywords if kw in text_lower)
        return min(count / 5, 1.0)


class StructuralExtractor:
    def __init__(self):
        self.boundary_detector = QuestionBoundaryDetector()

    def extract_structure(self, document: UnifiedDocument) -> AssessmentStructure:
        candidates = self.boundary_detector.detect_candidates(document)
        candidates = self._filter_candidates(candidates)

        questions = []
        shared_contexts = []
        visual_refs = []

        for candidate in candidates:
            question = self._build_question(candidate, document)
            if question:
                questions.append(question)

        questions = self._link_sub_questions(questions)
        questions = self._link_alternatives(questions)
        questions = self._associate_shared_context(questions, document, shared_contexts)
        questions = self._associate_visuals(questions, document, visual_refs)

        structure = AssessmentStructure(
            title=self._extract_title(document),
            subject=self._extract_subject(document),
            instructions=self._extract_instructions(document),
            sections=self._extract_sections(document),
            questions=questions,
            shared_contexts=shared_contexts,
            visual_elements=visual_refs,
        )
        structure.calculate_stats()
        return structure

    def _filter_candidates(self, candidates: List[QuestionCandidate]) -> List[QuestionCandidate]:
        seen_numbers = set()
        filtered = []
        for c in candidates:
            if c.question_number in seen_numbers:
                continue
            if len(" ".join(b.text for b in c.blocks)) < self.boundary_detector.min_question_text_length:
                continue
            seen_numbers.add(c.question_number)
            filtered.append(c)
        return filtered

    def _build_question(self, candidate: QuestionCandidate, document: UnifiedDocument) -> Optional[HierarchicalQuestion]:
        full_text = " ".join(b.text for b in candidate.blocks)
        clean_text_content = clean_text(full_text)

        marks = self._extract_marks(clean_text_content)
        question_text = self._remove_marks(clean_text_content)

        options = self._extract_options(candidate.blocks)
        question_text = self._remove_options(question_text, options)

        sub_questions = self._extract_sub_questions(candidate.blocks)
        if sub_questions:
            question_text = self._remove_sub_questions(question_text, sub_questions)

        alternatives = self._extract_alternatives(candidate.blocks)
        if alternatives:
            question_text = self._remove_alternatives(question_text, alternatives)

        q_type = self._classify_question_type(question_text, options, sub_questions, alternatives)

        boundary_confidence = self._calculate_boundary_confidence(candidate)
        structural_confidence = self._calculate_structural_confidence(question_text, options, sub_questions, marks)

        return HierarchicalQuestion(
            question_number=candidate.question_number,
            display_number=candidate.display_number,
            question_text=question_text.strip(),
            question_type=q_type,
            marks=marks,
            section=candidate.section,
            section_order=candidate.section_order,
            options=options,
            sub_questions=sub_questions,
            alternatives=alternatives,
            source_pages=candidate.page_numbers,
            bbox=candidate.bbox.to_dict() if candidate.bbox else None,
            boundary_confidence=boundary_confidence,
            structural_confidence=structural_confidence,
            extraction_method="rules",
        )

    def _extract_marks(self, text: str) -> Optional[float]:
        for pattern in self.boundary_detector.MARKS_PATTERNS:
            match = pattern.search(text)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass
        return None

    def _remove_marks(self, text: str) -> str:
        for pattern in self.boundary_detector.MARKS_PATTERNS:
            text = pattern.sub("", text)
        return text.strip()

    def _extract_options(self, blocks: List[DocumentBlock]) -> List[QuestionOption]:
        options = []
        for block in blocks:
            match = self.boundary_detector.OPTION_PATTERN.match(block.text.strip())
            if match:
                options.append(QuestionOption(
                    label=match.group(1).upper(),
                    text=match.group(2).strip(),
                    bbox=block.bbox.to_dict() if block.bbox else None,
                ))
        return options

    def _remove_options(self, text: str, options: List[QuestionOption]) -> str:
        for opt in options:
            text = text.replace(f"{opt.label}) {opt.text}", "")
            text = text.replace(f"({opt.label}) {opt.text}", "")
            text = text.replace(f"[{opt.label}] {opt.text}", "")
        return text.strip()

    def _extract_sub_questions(self, blocks: List[DocumentBlock]) -> List[SubQuestion]:
        sub_questions = []
        current_sub = None
        current_text = []

        for block in blocks:
            match = None
            for pattern in self.boundary_detector.SUB_QUESTION_PATTERNS:
                match = pattern.match(block.text.strip())
                if match:
                    break

            if match:
                if current_sub:
                    current_sub.question_text = " ".join(current_text).strip()
                    sub_questions.append(current_sub)
                current_sub = SubQuestion(
                    question_number=f"{match.group(1)}",
                    question_type=QuestionType.SUB_QUESTION,
                )
                current_text = [block.text[match.end():].strip()]
            elif current_sub:
                current_text.append(block.text)

        if current_sub:
            current_sub.question_text = " ".join(current_text).strip()
            sub_questions.append(current_sub)

        return sub_questions

    def _remove_sub_questions(self, text: str, sub_questions: List[SubQuestion]) -> str:
        for sub in sub_questions:
            text = text.replace(sub.question_text, "")
        return text.strip()

    def _extract_alternatives(self, blocks: List[DocumentBlock]) -> List[AlternativeQuestion]:
        alternatives = []
        full_text = " ".join(b.text for b in blocks)

        for pattern in self.boundary_detector.OR_PATTERNS:
            if pattern.search(full_text):
                parts = re.split(pattern, full_text, maxsplit=1)
                if len(parts) == 2:
                    alternatives.append(AlternativeQuestion(
                        question_number="ALT",
                        question_text=parts[1].strip(),
                        question_type=QuestionType.INTERNAL_CHOICE,
                        condition="OR",
                    ))
                break

        return alternatives

    def _remove_alternatives(self, text: str, alternatives: List[AlternativeQuestion]) -> str:
        for alt in alternatives:
            text = text.replace(alt.question_text, "")
        return text.strip()

    def _classify_question_type(
        self,
        text: str,
        options: List[QuestionOption],
        sub_questions: List[SubQuestion],
        alternatives: List[AlternativeQuestion],
    ) -> QuestionType:
        text_lower = text.lower()

        if alternatives:
            return QuestionType.INTERNAL_CHOICE

        if sub_questions:
            return QuestionType.SUB_QUESTION

        if len(options) >= 2:
            return QuestionType.MCQ

        diagram_keywords = ["draw", "diagram", "label", "labelled", "illustrate", "sketch", "figure"]
        if any(kw in text_lower for kw in diagram_keywords):
            return QuestionType.DIAGRAM_BASED

        assertion_keywords = ["assertion", "reason", "statement i", "statement ii"]
        if any(kw in text_lower for kw in assertion_keywords):
            return QuestionType.ASSERTION_REASON

        case_keywords = ["case study", "read the following", "based on the passage", "case-based"]
        if any(kw in text_lower for kw in case_keywords):
            return QuestionType.CASE_BASED

        long_keywords = ["explain", "describe", "discuss", "elaborate", "compare", "differentiate", "analyze"]
        if any(kw in text_lower for kw in long_keywords):
            return QuestionType.LONG_ANSWER

        short_keywords = ["define", "what is", "state", "name", "identify", "give", "list"]
        if any(kw in text_lower for kw in short_keywords):
            return QuestionType.SHORT_ANSWER

        return QuestionType.UNKNOWN

    def _calculate_boundary_confidence(self, candidate: QuestionCandidate) -> float:
        signals = candidate.boundary_signals
        weights = {
            "number_pattern": 0.3,
            "has_marks": 0.15,
            "has_options": 0.15,
            "text_length": 0.15,
            "question_keywords": 0.15,
            "sequential": 0.1,
        }
        return sum(signals.get(k, 0) * w for k, w in weights.items())

    def _calculate_structural_confidence(
        self,
        text: str,
        options: List[QuestionOption],
        sub_questions: List[SubQuestion],
        marks: Optional[float],
    ) -> float:
        score = 0.3
        if len(text) > 20:
            score += 0.2
        if marks:
            score += 0.15
        if options:
            score += 0.15
        if sub_questions:
            score += 0.1
        if len(text) > 100:
            score += 0.1
        return min(score, 0.95)

    def _link_sub_questions(self, questions: List[HierarchicalQuestion]) -> List[HierarchicalQuestion]:
        for q in questions:
            for sub in q.sub_questions:
                sub.parent_question_id = q.question_id
        return questions

    def _link_alternatives(self, questions: List[HierarchicalQuestion]) -> List[HierarchicalQuestion]:
        return questions

    def _associate_shared_context(
        self,
        questions: List[HierarchicalQuestion],
        document: UnifiedDocument,
        shared_contexts: List[SharedContext],
    ) -> List[HierarchicalQuestion]:
        for page in document.pages:
            for block in page.blocks:
                if block.block_type == BlockType.INSTRUCTION:
                    ctx = SharedContext(
                        text=block.text,
                        context_type="instruction",
                        source_pages=[page.page_number],
                        bbox=block.bbox.to_dict() if block.bbox else None,
                    )
                    shared_contexts.append(ctx)
                    for q in questions:
                        if q.source_pages and page.page_number in q.source_pages:
                            q.shared_context_id = ctx.context_id
        return questions

    def _associate_visuals(
        self,
        questions: List[HierarchicalQuestion],
        document: UnifiedDocument,
        visual_refs: List[VisualReference],
    ) -> List[HierarchicalQuestion]:
        for page in document.pages:
            for visual in page.visual_elements:
                vref = VisualReference(
                    element_id=visual.element_id,
                    element_type=visual.element_type,
                    description=visual.description or "",
                    page_number=page.page_number,
                    bbox=visual.bbox.to_dict() if visual.bbox else None,
                    image_path=visual.image_path,
                )
                visual_refs.append(vref)
                for q in questions:
                    if page.page_number in q.source_pages:
                        q.visual_references.append(vref)
        return questions

    def _extract_title(self, document: UnifiedDocument) -> Optional[str]:
        for page in document.pages[:2]:
            for block in page.blocks:
                if block.block_type == BlockType.TITLE:
                    return block.text
        return None

    def _extract_subject(self, document: UnifiedDocument) -> Optional[str]:
        for page in document.pages[:3]:
            for block in page.blocks:
                if block.block_type == BlockType.METADATA:
                    if "subject" in block.text.lower():
                        return block.text
        return None

    def _extract_instructions(self, document: UnifiedDocument) -> List[str]:
        instructions = []
        for page in document.pages[:3]:
            for block in page.blocks:
                if block.block_type == BlockType.INSTRUCTION:
                    instructions.append(block.text)
        return instructions

    def _extract_sections(self, document: UnifiedDocument) -> List[Dict[str, Any]]:
        sections = []
        seen = set()
        for page in document.pages:
            for block in page.blocks:
                if block.block_type == BlockType.SECTION:
                    name = block.text.strip()
                    if name not in seen:
                        seen.add(name)
                        sections.append({"name": name, "page": page.page_number})
        return sections


structural_extractor = StructuralExtractor()