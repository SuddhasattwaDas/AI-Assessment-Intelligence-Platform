import re
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass

from rapidfuzz import fuzz

try:
    from app.services.embedding_service import get_embedding_service, similarity
    EMBEDDING_AVAILABLE = True
except ImportError:
    EMBEDDING_AVAILABLE = False
    def similarity(vec_a, vec_b):
        return 0.0


def convert_bbox(bbox: Dict) -> Optional[Dict]:
    """Convert bbox from x,y,width,height to x0,y0,x1,y1 format.

    Returns None if bbox is invalid or missing, instead of returning
    a full-page fallback bbox.
    """
    if not bbox:
        return None
    # Handle both formats
    if "x0" in bbox:
        # Validate bbox has reasonable dimensions
        x0 = bbox.get("x0", 0)
        y0 = bbox.get("y0", 0)
        x1 = bbox.get("x1", 0)
        y1 = bbox.get("y1", 0)
        if x1 > x0 and y1 > y0:
            return bbox
        return None
    x = bbox.get("x", 0)
    y = bbox.get("y", 0)
    w = bbox.get("width", 0)
    h = bbox.get("height", 0)
    if w > 0 and h > 0:
        return {"x0": x, "y0": y, "x1": x + w, "y1": y + h}
    return None


@dataclass
class MappingResult:
    question_number: str
    question_text: str
    question_type: str
    marks: Optional[float]
    student_answer: Optional[str]
    answer_found: bool
    confidence: float
    status: str  # ANSWER_MAPPED, ANSWER_NOT_FOUND, ANSWER_UNMATCHED, ANSWER_MULTI_PAGE
    answer_regions: List[Dict[str, Any]]
    source_pages: List[int]
    spans_pages: bool
    is_duplicate: bool = False


class MappingService:
    """
    Advanced answer mapping with support for:
    - Out-of-order answers
    - Multi-page answers
    - Unmatched answers (student answered but no question exists)
    - Visual region tracking for highlighting
    - Fuzzy matching for question number variations
    - Semantic similarity matching via embeddings
    """

    def __init__(self, embedding_service=None):
        self.embedding_service = embedding_service

    @staticmethod
    def normalize_answer(answer: str) -> str:
        if not answer:
            return ""
        answer = answer.lower().strip()
        answer = re.sub(r"[^a-z0-9\s]", "", answer)
        answer = re.sub(r"\s+", " ", answer)
        return answer

    @classmethod
    def find_mcq_answer(cls, student_answer: str, options: list[str]):
        normalized_student = cls.normalize_answer(student_answer)
        best_match = None
        best_score = 0

        for option in options:
            normalized_option = cls.normalize_answer(option)
            score = fuzz.ratio(normalized_student, normalized_option)
            if score > best_score:
                best_score = score
                best_match = option

        return best_match, best_score

    @classmethod
    def map_answers(
        cls,
        questions: List[Dict[str, Any]],
        extracted_answers: List[Dict[str, Any]],
        embedding_service=None,
    ) -> List[MappingResult]:
        """
        Map extracted answers to questions.

        Args:
            questions: List of question dicts from question extraction
            extracted_answers: List of answer dicts from answer extraction (with regions)
            embedding_service: Optional embedding service for semantic matching

        Returns:
            List of MappingResult with full mapping info
        """
        # Build lookup for questions by number
        question_map = {}
        for q in questions:
            q_num = cls._extract_question_number(q.get("question_number", ""))
            if q_num:
                question_map[q_num] = q

        # Build lookup for answers by number (handle duplicates)
        answer_map = {}
        for ans in extracted_answers:
            q_num = ans.get("question_number")
            if q_num is None:
                continue
            if q_num not in answer_map:
                answer_map[q_num] = []
            answer_map[q_num].append(ans)

        # Track which questions and answers have been matched
        matched_questions: Set[int] = set()
        matched_answer_indices: Set[int] = set()

        results = []
        unmatched_questions = []
        unmatched_answers = []

        # First pass: direct number matching
        for q_num, question in question_map.items():
            if q_num in answer_map:
                answers = answer_map[q_num]
                # If multiple answers for same question, merge or pick best
                if len(answers) > 1:
                    merged = cls._merge_multi_answers(answers)
                    merged["question_number"] = q_num
                    answers = [merged]

                ans = answers[0]
                matched_questions.add(q_num)
                # Mark all answer indices as matched
                for idx, a in enumerate(extracted_answers):
                    if a.get("question_number") == q_num:
                        matched_answer_indices.add(idx)

                result = cls._build_mapping_result(question, ans, "ANSWER_MAPPED")
                results.append(result)
        # Sort results by question number
        # Sort results by question number
        results.sort(key=lambda r: r.question_number)

        return results
        
        return results
    
    @classmethod
    def _extract_question_number(cls, q_str: str) -> Optional[str]:
        """Extract question number as string from various formats."""
        if not q_str:
            return None
        if isinstance(q_str, int):
            return str(q_str)
        match = re.search(r"(\d+)", str(q_str))
        return match.group(1) if match else None

        results.append(result)
        # Sort results by question number
        results.sort(key=lambda r: r.question_number)
        
        return results


    @classmethod
    def _find_semantic_match(cls, question: Dict, extracted_answers: List[Dict], embedding_service) -> Optional[Dict]:
        """
        Find semantic match for a question among extracted answers.
        Returns dict with answer and index if match found, None otherwise.
        """
        if not embedding_service or not EMBEDDING_AVAILABLE:
            return None

        question_text = question.get("question_text", "")
        if not question_text:
            return None

        # Build list of candidate answers (only unmatched ones)
        candidates = []
        for idx, ans in enumerate(extracted_answers):
            if ans.get("question_number") is None:
                continue
            answer_text = ans.get("text", "")
            if not answer_text or len(answer_text.strip()) < 5:
                continue
            candidates.append({"index": idx, "answer": ans, "text": answer_text})

        if not candidates:
            return None

        try:
            # Generate embeddings
            question_embedding = embedding_service.embed_text(question.get("normalized_text", question_text))
            candidate_texts = [c["text"] for c in candidates]
            candidate_embeddings = embedding_service.embed_batch(candidate_texts)

            # Compute similarities
            best_score = 0.0
            best_match = None

            for i, candidate in enumerate(candidates):
                sim = similarity(question_embedding, candidate_embeddings[i])
                # Boost score if question numbers match
                question_num = question.get("question_number", "")
                answer_num = candidate["answer"].get("question_number", "")
                if question_num and answer_num and question_num == answer_num:
                    sim += 0.2  # Boost for matching numbers

                if sim > best_score:
                    best_score = sim
                    best_match = {"answer": candidate["answer"], "index": candidate["index"], "score": sim}

            # Only accept if score is above threshold
            if best_match and best_match["score"] >= 0.65:
                return best_match

        except Exception as e:
            logger.error(f"Semantic matching failed: {e}")

        return None

    @classmethod
    def _merge_multi_answers(cls, answers: List[Dict]) -> Dict:
        """Merge multiple answer segments for the same question."""
        if len(answers) == 1:
            return answers[0]

        # Sort by page
        answers.sort(key=lambda a: a.get("source_pages", [999])[0])

        merged_text = "\n\n".join(a.get("text", "") for a in answers)
        all_regions = []
        all_pages = set()
        spans_pages = False

        for ans in answers:
            q_num = ans.get("question_number")
            for region in ans.get("answer_regions", []):
                # Convert bbox format
                region_copy = region.copy()
                if "bbox" in region_copy:
                    region_copy["bbox"] = convert_bbox(region_copy["bbox"])
                # Ensure question_number is string
                if "question_number" not in region_copy:
                    region_copy["question_number"] = str(q_num) if q_num else "0"
                # Add text_preview if missing
                if "text_preview" not in region_copy:
                    region_copy["text_preview"] = region_copy.get("text", "")[:200]
                all_regions.append(region_copy)
            all_pages.update(ans.get("source_pages", []))
            if ans.get("spans_pages"):
                spans_pages = True

        return {
            "question_number": answers[0].get("question_number"),
            "text": merged_text,
            "confidence": max(a.get("confidence", 0) for a in answers),
            "answer_regions": all_regions,
            "source_pages": sorted(all_pages),
            "spans_pages": spans_pages,
        }

    @classmethod
    def _build_mapping_result(cls, question: Dict, answer: Dict, status: str) -> MappingResult:
        """Build mapping result from question and answer."""
        q_num = cls._extract_question_number(question.get("question_number", ""))

        # Convert answer_regions bbox format
        answer_regions = answer.get("answer_regions", [])
        converted_regions = []
        for region in answer_regions:
            converted_region = region.copy()
            if "bbox" in converted_region:
                converted_region["bbox"] = convert_bbox(converted_region["bbox"])
            # Ensure question_number is string in answer_regions
            if "question_number" in converted_region:
                converted_region["question_number"] = str(converted_region["question_number"])
            else:
                converted_region["question_number"] = str(q_num) if q_num else "0"
            # Add text_preview if missing
            if "text_preview" not in converted_region:
                converted_region["text_preview"] = converted_region.get("text", "")[:200]
            converted_regions.append(converted_region)

        return MappingResult(
            question_number=q_num or "0",
            question_text=question.get("question_text", ""),
            question_type=question.get("question_type", "UNKNOWN"),
            marks=question.get("marks"),
            student_answer=answer.get("text"),
            answer_found=True,
            confidence=answer.get("confidence", 0.5),
            status=status,
            answer_regions=converted_regions,
            source_pages=answer.get("source_pages", []),
            spans_pages=answer.get("spans_pages", False),
        )

    @classmethod
    def get_mapping_summary(cls, mappings: List[MappingResult]) -> Dict[str, Any]:
        """Generate summary statistics for the mapping."""
        total = len(mappings)
        answered = sum(1 for m in mappings if m.answer_found)
        not_found = sum(1 for m in mappings if m.status == "ANSWER_NOT_FOUND")
        unmatched = sum(1 for m in mappings if m.status == "ANSWER_UNMATCHED")
        multi_page = sum(1 for m in mappings if m.spans_pages)

        return {
            "total_questions": total,
            "answered": answered,
            "unanswered": not_found,
            "unmatched_answers": unmatched,
            "multi_page_answers": multi_page,
            "unanswered_questions": [m.question_number for m in mappings if m.status == "ANSWER_NOT_FOUND"],
            "unmatched_question_numbers": [m.question_number for m in mappings if m.status == "ANSWER_UNMATCHED"],
        }


def map_answers(
    questions: List[Dict[str, Any]], 
    extracted_answers: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Main entry point for answer mapping.
    Returns dict with mappings and debug info.
    """
    # Try to get embedding service for semantic matching
    embedding_service = None
    if EMBEDDING_AVAILABLE:
        try:
            from app.services.embedding_service import get_embedding_service
            embedding_service = get_embedding_service()
        except Exception as e:
            logger.warning(f"Could not load embedding service: {e}")

    mapping_service = MappingService()
    mapped_results = mapping_service.map_answers(questions, extracted_answers, embedding_service)

    # Convert to serializable format
    mapped_answers = []
    for result in mapped_results:
        mapped_answers.append({
            "question_number": result.question_number,
            "question_text": result.question_text,
            "question_type": result.question_type,
            "marks": result.marks,
            "student_answer": result.student_answer,
            "answer_found": result.answer_found,
            "confidence": result.confidence,
            "status": result.status,
            "answer_regions": result.answer_regions,
            "source_pages": result.source_pages,
            "spans_pages": result.spans_pages,
            "is_duplicate": result.is_duplicate,
        })

    debug = mapping_service.get_mapping_summary(mapped_results)

    return {
        "mapped_answers": mapped_answers,
        "debug": debug,
    }
