import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from app.domain.hierarchical_question import (
    HierarchicalQuestion,
    QuestionType,
    QuestionOption,
)
from app.services.ai_validator import ai_validator


@dataclass
class AnswerResult:
    question_id: str
    question_number: str
    answer_content: str
    answer_format: str
    confidence: float
    marks_allocated: float
    key_points: List[str]
    requires_diagram: bool
    diagram_description: Optional[str] = None
    validation_status: str = "generated"


class AnswerIntelligenceService:
    MARKS_TEMPLATES = {
        1: "concise",
        2: "short_structured",
        3: "structured",
        4: "detailed_structured",
        5: "comprehensive",
    }

    def __init__(self):
        self.llm_available = ai_validator.is_available()

    @staticmethod
    def _parse_json(content: str) -> Dict[str, Any]:
        """Parse LLM output that may be wrapped in markdown or reasoning text."""
        if not content:
            raise ValueError("empty LLM response")
        text = content.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        import re
        code_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if code_block:
            return json.loads(code_block.group(1))
        obj = re.search(r"(\{.*\})", text, re.DOTALL)
        if obj:
            return json.loads(obj.group(1))
        raise ValueError(f"not JSON: {content[:200]}")

    def generate_answer(
        self,
        question: HierarchicalQuestion,
        context: Optional[str] = None,
    ) -> AnswerResult:
        if question.question_type == QuestionType.MCQ:
            return self._generate_mcq_answer(question)
        elif question.question_type == QuestionType.DIAGRAM_BASED:
            return self._generate_diagram_answer(question, context)
        elif question.question_type in (QuestionType.SHORT_ANSWER, QuestionType.FILL_IN_BLANK):
            return self._generate_short_answer(question, context)
        elif question.question_type == QuestionType.LONG_ANSWER:
            return self._generate_long_answer(question, context)
        elif question.question_type == QuestionType.ASSERTION_REASON:
            return self._generate_assertion_reason_answer(question, context)
        elif question.question_type == QuestionType.CASE_BASED:
            return self._generate_case_based_answer(question, context)
        elif question.question_type == QuestionType.NUMERICAL:
            return self._generate_numerical_answer(question, context)
        else:
            return self._generate_generic_answer(question, context)

    def _generate_mcq_answer(self, question: HierarchicalQuestion) -> AnswerResult:
        correct_option = None
        for opt in question.options:
            if opt.is_correct:
                correct_option = opt
                break

        if correct_option:
            answer = f"{correct_option.label}) {correct_option.text}"
            confidence = 0.95
        elif question.options:
            answer = f"{question.options[0].label}) {question.options[0].text}"
            confidence = 0.3
        else:
            answer = "Unable to determine - no options available"
            confidence = 0.1

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format="mcq",
            confidence=confidence,
            marks_allocated=question.marks or 1,
            key_points=[answer],
            requires_diagram=False,
        )

    def _generate_short_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 1
        format_type = self._get_format_for_marks(marks)

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_answer(
                question, format_type, context, "short"
            )
        else:
            answer, key_points, confidence = self._template_short_answer(question, marks)

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format=format_type,
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram=False,
        )

    def _generate_long_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 5
        format_type = self._get_format_for_marks(marks)

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_answer(
                question, format_type, context, "long"
            )
        else:
            answer, key_points, confidence = self._template_long_answer(question, marks)

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format=format_type,
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram="diagram" in question.question_text.lower(),
        )

    def _generate_diagram_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 3
        diagram_desc = question.metadata.get("diagram_description", "")
        labels = question.metadata.get("diagram_labels", [])

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_diagram_answer(
                question, marks, diagram_desc, labels, context
            )
        else:
            answer, key_points, confidence = self._template_diagram_answer(question, marks, labels)

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format="diagram",
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram=True,
            diagram_description=diagram_desc,
        )

    def _generate_assertion_reason_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 2

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_assertion_reason(question, marks, context)
        else:
            answer = "Assertion and Reason analysis required."
            key_points = ["Assertion evaluation", "Reason evaluation", "Relationship"]
            confidence = 0.4

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format="assertion_reason",
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram=False,
        )

    def _generate_case_based_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 3

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_case_answer(question, marks, context)
        else:
            answer = "Case study analysis required based on provided passage."
            key_points = ["Key facts from case", "Application of concepts", "Conclusion"]
            confidence = 0.4

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format="case_based",
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram=False,
        )

    def _generate_numerical_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 2

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_numerical(question, marks, context)
        else:
            answer = "Numerical solution required."
            key_points = ["Given values", "Formula", "Calculation", "Final answer with units"]
            confidence = 0.4

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format="numerical",
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram=False,
        )

    def _generate_generic_answer(self, question: HierarchicalQuestion, context: Optional[str]) -> AnswerResult:
        marks = question.marks or 2

        if self.llm_available:
            answer, key_points, confidence = self._llm_generate_generic(question, marks, context)
        else:
            answer = f"Answer for {question.question_type.value} type question."
            key_points = ["Key concept", "Explanation", "Conclusion"]
            confidence = 0.3

        return AnswerResult(
            question_id=question.question_id,
            question_number=question.question_number,
            answer_content=answer,
            answer_format="generic",
            confidence=confidence,
            marks_allocated=marks,
            key_points=key_points,
            requires_diagram=False,
        )

    def _get_format_for_marks(self, marks: float) -> str:
        for threshold in sorted(self.MARKS_TEMPLATES.keys(), reverse=True):
            if marks >= threshold:
                return self.MARKS_TEMPLATES[threshold]
        return "concise"

    def _template_short_answer(self, question: HierarchicalQuestion, marks: float) -> tuple:
        qt = question.question_text.lower()
        if "define" in qt or "what is" in qt:
            return (f"Definition of the concept asked in Q{question.display_number}.", ["Definition"], 0.5)
        elif "state" in qt or "name" in qt or "list" in qt:
            return (f"Key points for Q{question.display_number}.", ["Point 1", "Point 2"], 0.5)
        else:
            return (f"Answer for Q{question.display_number}.", ["Main point"], 0.4)

    def _template_long_answer(self, question: HierarchicalQuestion, marks: float) -> tuple:
        structure = [
            "Introduction/Definition",
            "Main Explanation with Points",
            "Examples/Applications",
            "Diagram/Flowchart (if applicable)",
            "Conclusion",
        ]
        return (
            f"Structured answer for Q{question.display_number} ({marks} marks):\n" +
            "\n".join(f"{i+1}. {s}" for i, s in enumerate(structure)),
            structure,
            0.5,
        )

    def _template_diagram_answer(
        self,
        question: HierarchicalQuestion,
        marks: float,
        labels: List[Dict],
    ) -> tuple:
        if labels:
            label_desc = "\n".join(f"- {l['label']}: {l.get('description', 'Label description')}" for l in labels)
            return (
                f"Diagram for Q{question.display_number} ({marks} marks):\n"
                f"[Diagram should be drawn here]\n\n"
                f"Labels:\n{label_desc}",
                [f"Label {l['label']}" for l in labels],
                0.5,
            )
        return (
            f"Diagram for Q{question.display_number} ({marks} marks):\n"
            f"[Draw and label the required diagram]",
            ["Diagram drawing", "Labeling"],
            0.4,
        )

    def _llm_generate_answer(
        self,
        question: HierarchicalQuestion,
        format_type: str,
        context: Optional[str],
        answer_type: str,
    ) -> tuple:
        prompt = self._build_answer_prompt(question, format_type, context, answer_type)
        try:
            response = ai_validator.client.chat.completions.create(
                model=ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert educator generating accurate, marks-appropriate answers."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1500,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            data = self._parse_json(response.choices[0].message.content)
            confidence = data.get("confidence", 0.8)
            if isinstance(confidence, str):
                try:
                    confidence = float(confidence)
                except ValueError:
                    confidence = 0.8
            return (
                data.get("answer", ""),
                data.get("key_points", []),
                confidence,
            )
        except Exception:
            return self._template_short_answer(question, question.marks or 1)

    def _llm_generate_diagram_answer(
        self,
        question: HierarchicalQuestion,
        marks: float,
        diagram_desc: str,
        labels: List[Dict],
        context: Optional[str],
    ) -> tuple:
        prompt = f"""Generate a diagram-based answer for an examination question.

QUESTION: {question.question_text}
MARKS: {marks}
DIAGRAM DESCRIPTION: {diagram_desc}
LABELS: {json.dumps(labels)}
CONTEXT: {context or 'None'}

Generate a description of what the diagram should show and how to label it.
Format as JSON with: answer, key_points, confidence"""
        try:
            response = ai_validator.client.chat.completions.create(
                model=ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert at describing educational diagrams."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1000,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            data = self._parse_json(response.choices[0].message.content)
            return (
                data.get("answer", ""),
                data.get("key_points", []),
                data.get("confidence", 0.7),
            )
        except Exception:
            return self._template_diagram_answer(question, marks, labels)

    def _llm_generate_assertion_reason(
        self,
        question: HierarchicalQuestion,
        marks: float,
        context: Optional[str],
    ) -> tuple:
        prompt = f"""Analyze this Assertion-Reason question.

QUESTION: {question.question_text}
MARKS: {marks}
CONTEXT: {context or 'None'}

Provide: assertion evaluation, reason evaluation, relationship, final answer.
Format as JSON with: answer, key_points, confidence"""
        try:
            response = ai_validator.client.chat.completions.create(
                model=ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert at assertion-reason analysis."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1000,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            data = self._parse_json(response.choices[0].message.content)
            return (
                data.get("answer", ""),
                data.get("key_points", []),
                data.get("confidence", 0.7),
            )
        except Exception:
            return ("Assertion-Reason analysis required.", ["Assertion", "Reason", "Relationship"], 0.4)

    def _llm_generate_case_answer(
        self,
        question: HierarchicalQuestion,
        marks: float,
        context: Optional[str],
    ) -> tuple:
        prompt = f"""Analyze this case-based question.

QUESTION: {question.question_text}
MARKS: {marks}
CONTEXT: {context or 'None'}

Provide structured case analysis.
Format as JSON with: answer, key_points, confidence"""
        try:
            response = ai_validator.client.chat.completions.create(
                model=ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert at case study analysis."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1000,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            data = self._parse_json(response.choices[0].message.content)
            return (
                data.get("answer", ""),
                data.get("key_points", []),
                data.get("confidence", 0.7),
            )
        except Exception:
            return ("Case study analysis required.", ["Case facts", "Concepts", "Analysis", "Conclusion"], 0.4)

    def _llm_generate_numerical(
        self,
        question: HierarchicalQuestion,
        marks: float,
        context: Optional[str],
    ) -> tuple:
        prompt = f"""Solve this numerical problem.

QUESTION: {question.question_text}
MARKS: {marks}
CONTEXT: {context or 'None'}

Provide step-by-step solution with final answer and units.
Format as JSON with: answer, key_points, confidence"""
        try:
            response = ai_validator.client.chat.completions.create(
                model=ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert at solving numerical problems."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=1000,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            data = self._parse_json(response.choices[0].message.content)
            return (
                data.get("answer", ""),
                data.get("key_points", []),
                data.get("confidence", 0.7),
            )
        except Exception:
            return ("Numerical solution required.", ["Given", "Formula", "Calculation", "Answer with units"], 0.4)

    def _llm_generate_generic(
        self,
        question: HierarchicalQuestion,
        marks: float,
        context: Optional[str],
    ) -> tuple:
        prompt = f"""Generate an answer for this question.

QUESTION: {question.question_text}
TYPE: {question.question_type.value}
MARKS: {marks}
CONTEXT: {context or 'None'}

Provide appropriate answer.
Format as JSON with: answer, key_points, confidence"""
        try:
            response = ai_validator.client.chat.completions.create(
                model=ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert educator."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=1000,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            data = self._parse_json(response.choices[0].message.content)
            return (
                data.get("answer", ""),
                data.get("key_points", []),
                data.get("confidence", 0.6),
            )
        except Exception:
            return (f"Answer for {question.question_type.value}.", ["Key concept"], 0.3)

    def _build_answer_prompt(
        self,
        question: HierarchicalQuestion,
        format_type: str,
        context: Optional[str],
        answer_type: str,
    ) -> str:
        marks = question.marks or 2
        return f"""Generate a {answer_type} answer for an examination question.

QUESTION: {question.question_text}
QUESTION TYPE: {question.question_type.value}
MARKS: {marks}
EXPECTED FORMAT: {format_type}
CONTEXT: {context or 'None'}

REQUIREMENTS:
- Answer must be appropriate for {marks} marks
- Use {format_type} format
- Include key concepts and terminology
- Be accurate and concise

RESPOND IN JSON:
{{
  "answer": "complete answer text",
  "key_points": ["point1", "point2", ...],
  "confidence": 0.0-1.0
}}"""

    def generate_all_answers(
        self,
        questions: List[HierarchicalQuestion],
        document: Optional['UnifiedDocument'] = None,
    ) -> List[AnswerResult]:
        results = []
        for q in questions:
            ctx = None
            if document and q.shared_context_id:
                for sc in getattr(document, 'shared_contexts', []):
                    if sc.context_id == q.shared_context_id:
                        ctx = sc.text
                        break
            results.append(self.generate_answer(q, ctx))
        return results


answer_intelligence = AnswerIntelligenceService()