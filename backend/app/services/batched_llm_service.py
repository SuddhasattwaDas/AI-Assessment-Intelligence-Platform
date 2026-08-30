import json
import os
import time
import logging
import re
from typing import List, Dict, Any, Optional

from groq import Groq, RateLimitError

logger = logging.getLogger(__name__)


class BatchedLLMError(Exception):
    """Raised when the LLM API call fails."""
    pass


class BatchedLLMService:
    """
    Batched LLM service to reduce API calls.
    Uses Groq with qwen/qwen3.6-27b model.
    """

    def __init__(self):
        from app.core.config import settings

        self.api_key = settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY")
        self.model = settings.GROQ_MODEL

        self.client = None
        self._call_count = 0
        self._last_call_time = 0
        self._auth_valid = None

        if self.api_key:
            self.client = Groq(api_key=self.api_key)
            logger.info("BatchedLLMService initialized with model: %s", self.model)
        else:
            logger.warning("GROQ_API_KEY not found. AI features will be unavailable.")

    def is_available(self) -> bool:
        """Return whether the LLM client is configured."""
        return self.client is not None

    def _rate_limit_wait(self):
        """Enforce a minimum delay between API calls."""
        min_interval = 0.5
        elapsed = time.time() - self._last_call_time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)

    def _extract_json(self, text: str) -> str:
        """Extract JSON from text that may contain reasoning or other content."""
        text = text.strip()

        # Try direct JSON
        if text.startswith('{'):
            try:
                json.loads(text)
                return text
            except json.JSONDecodeError:
                pass

        # Try markdown code blocks
        json_block = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_block:
            try:
                json.loads(json_block.group(1))
                return json_block.group(1)
            except json.JSONDecodeError:
                pass

        # Try to find any JSON-like object
        json_match = re.search(r'(\{.*\})', text, re.DOTALL)
        if json_match:
            try:
                json.loads(json_match.group(1))
                return json_match.group(1)
            except json.JSONDecodeError:
                pass

        return text

    def call_llm(
        self,
        prompt: str,
        system_prompt: str = None,
        max_retries: int = 3,
    ) -> str:
        """Make a single LLM call with retry handling."""
        if not self.client:
            raise RuntimeError("LLM client is not configured. Check GROQ_API_KEY.")

        self._rate_limit_wait()

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt or "You are a precise expert. Output only valid JSON.",
                        },
                        {
                            "role": "user",
                            "content": prompt,
                        },
                    ],
                    temperature=0.1,
                    max_tokens=4000,
                    response_format={"type": "json_object"},
                )

                self._call_count += 1
                self._last_call_time = time.time()

                content = response.choices[0].message.content
                if not content:
                    raise ValueError("LLM returned an empty response.")

                return self._extract_json(content)

            except RateLimitError:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning("Rate limited. Waiting %ss (attempt %s/%s)", wait_time, attempt + 1, max_retries)
                    time.sleep(wait_time)
                    continue
                raise

            except Exception as e:
                error_msg = str(e).lower()
                if "401" in error_msg or "unauthorized" in error_msg or "authentication" in error_msg:
                    raise BatchedLLMError(f"Invalid API key: {e}")
                if "429" in error_msg or "rate limit" in error_msg or "quota" in error_msg:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt
                        logger.warning("Rate limited. Waiting %ss (attempt %s/%s)", wait_time, attempt + 1, max_retries)
                        time.sleep(wait_time)
                        continue
                logger.error("LLM call failed: %s", e)
                raise

        raise RuntimeError("Maximum LLM retries exceeded.")

    def batch_validate_questions(
        self,
        questions: List[Dict[str, Any]],
        document_context: str,
    ) -> List[Dict[str, Any]]:
        """Validate multiple questions in a single LLM call."""
        if not questions:
            return []

        if not self.is_available():
            return [
                {
                    "is_valid": True,
                    "confidence": q.get("confidence", 0.5),
                    "issues": ["AI unavailable"],
                    "suggestions": [],
                    "corrected_question": None,
                }
                for q in questions
            ]

        if self._auth_valid is False:
            return [
                {
                    "is_valid": True,
                    "confidence": q.get("confidence", 0.5) * 0.7,
                    "issues": ["AI validation skipped: invalid API key"],
                    "suggestions": [],
                    "corrected_question": None,
                }
                for q in questions
            ]

        questions_json = []
        for i, q in enumerate(questions):
            questions_json.append({
                "index": i,
                "question_number": q.get("question_number", f"Q{i + 1}"),
                "question_text": q.get("question_text", ""),
                "question_type": q.get("question_type", "UNKNOWN"),
                "marks": q.get("marks"),
                "options": q.get("options", []),
                "sub_questions": q.get("sub_questions", []),
                "alternatives": q.get("alternatives", []),
                "confidence": q.get("confidence", 0.5),
            })

        prompt = f"""
You are an expert examination paper analyzer.

Validate ALL questions below in a SINGLE response.

DOCUMENT CONTEXT:
{document_context[:2000]}

QUESTIONS TO VALIDATE:
{json.dumps(questions_json, indent=2)}

For every question validate:
1. Is this a valid question?
2. Is the question number correct?
3. Is the question text complete?
4. Are options correctly attached?
5. Are sub-parts correctly identified?
6. Are OR alternatives correctly identified?
7. Are marks correctly extracted?
8. Is the question type correctly classified?

Return ONLY valid JSON:
{{
  "validations": [
    {{
      "index": 0,
      "is_valid": true,
      "confidence": 0.0,
      "issues": [],
      "suggestions": [],
      "corrected_question": null
    }}
  ]
}}
"""

        try:
            response = self.call_llm(prompt)
            data = json.loads(response)
            validations = data.get("validations", [])

            results = []
            for i, q in enumerate(questions):
                validation = next((v for v in validations if v.get("index") == i), None)
                if validation:
                    results.append(validation)
                else:
                    results.append({
                        "is_valid": True,
                        "confidence": q.get("confidence", 0.5),
                        "issues": ["Validation missing from batch response"],
                        "suggestions": [],
                        "corrected_question": None,
                    })
            return results

        except BatchedLLMError:
            self._auth_valid = False
            logger.error("Batch validation failed: invalid API key")
            return [
                {
                    "is_valid": True,
                    "confidence": q.get("confidence", 0.5) * 0.7,
                    "issues": ["AI validation skipped: invalid API key"],
                    "suggestions": [],
                    "corrected_question": None,
                }
                for q in questions
            ]
        except Exception as e:
            logger.error("Batch validation failed: %s", e)
            return [
                {
                    "is_valid": True,
                    "confidence": q.get("confidence", 0.5) * 0.8,
                    "issues": [f"Batch failed: {e}"],
                    "suggestions": [],
                    "corrected_question": None,
                }
                for q in questions
            ]

    def batch_grade_questions(
        self,
        questions_with_answers: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Grade multiple questions in a single LLM call."""
        if not questions_with_answers:
            return []

        if not self.is_available():
            return [
                {
                    "score": 0,
                    "is_correct": False,
                    "feedback": "AI unavailable",
                    "key_concepts": [],
                    "confidence": 0,
                }
                for _ in questions_with_answers
            ]

        if self._auth_valid is False:
            return [
                {
                    "score": 0,
                    "is_correct": False,
                    "feedback": "AI grading skipped: invalid API key",
                    "key_concepts": [],
                    "confidence": 0,
                }
                for _ in questions_with_answers
            ]

        grading_items = []
        for i, item in enumerate(questions_with_answers):
            grading_items.append({
                "index": i,
                "question_number": item.get("question_number", i + 1),
                "question_text": item.get("question_text", ""),
                "question_type": item.get("question_type", "UNKNOWN"),
                "marks": item.get("marks", 1),
                "student_answer": item.get("student_answer", ""),
            })

        type_guidance = {
            "MCQ": "Check if student's answer matches correct option. Full marks if correct, 0 if incorrect.",
            "MULTIPLE_SELECT": "Check if all correct options selected. Partial credit for partially correct.",
            "TRUE_FALSE": "Check if True/False matches correct answer.",
            "SHORT_ANSWER": "Award up to marks. Check for key concepts. Partial credit.",
            "LONG_ANSWER": "Award up to marks. Look for: structure, key concepts, depth, examples. Partial credit.",
            "CASE_BASED": "Check: case understanding, concept application, reasoning. Partial credit.",
            "ASSERTION_REASON": "Check assertion, reason, and relationship. Each part partial credit.",
            "NUMERICAL": "Check formula, calculation, final answer with units. Partial for steps.",
            "DIAGRAM_BASED": "Check key features labeled, correct structure. Description-based partial credit.",
            "FILL_IN_BLANK": "Exact or near-exact match required.",
        }

        # Group by type
        type_groups = {}
        for item in grading_items:
            t = item["question_type"]
            if t not in type_groups:
                type_groups[t] = []
            type_groups[t].append(item)

        prompt_parts = ["You are an expert examiner. Grade ALL questions below in a SINGLE response."]

        for q_type, items in type_groups.items():
            guidance = type_guidance.get(q_type, "Grade based on correctness and completeness.")
            prompt_parts.append(f"\n--- {q_type} Questions (Guidance: {guidance}) ---")
            for item in items:
                prompt_parts.append(f"""
Index: {item['index']}
Question: {item['question_text']}
Marks: {item['marks']}
Student Answer: {item['student_answer']}
""")

        prompt_parts.append("""
RESPOND IN JSON FORMAT:
{
  "gradings": [
    {
      "index": 0,
      "expected_answer": "Brief expected answer",
      "is_correct": false,
      "score": 0.0,
      "feedback": "Specific constructive feedback",
      "key_concepts": ["concept1", "concept2"],
      "confidence": 0.0
    }
  ]
}""")

        prompt = "\n".join(prompt_parts)

        try:
            response = self.call_llm(prompt)
            data = json.loads(response)
            gradings = data.get("gradings", [])

            results = []
            for i, item in enumerate(questions_with_answers):
                grading = next((g for g in gradings if g.get("index") == i), None)
                if grading:
                    results.append(grading)
                else:
                    results.append({
                        "expected_answer": "",
                        "is_correct": False,
                        "score": 0.0,
                        "feedback": "Grading missing from batch response",
                        "key_concepts": [],
                        "confidence": 0.0,
                    })
            return results

        except BatchedLLMError:
            self._auth_valid = False
            return [
                {
                    "score": 0,
                    "is_correct": False,
                    "feedback": "AI grading skipped: invalid API key",
                    "key_concepts": [],
                    "confidence": 0,
                }
                for _ in questions_with_answers
            ]
        except Exception as e:
            logger.error("Batch grading failed: %s", e)
            return [
                {
                    "score": 0,
                    "is_correct": False,
                    "feedback": f"Batch failed: {e}",
                    "key_concepts": [],
                    "confidence": 0,
                }
                for _ in questions_with_answers
            ]


batched_llm_service = BatchedLLMService()