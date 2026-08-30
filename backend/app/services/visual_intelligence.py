import fitz
import base64
import io
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from app.domain.unified_document import (
    UnifiedDocument,
    VisualElement,
    BoundingBox,
)
from app.domain.hierarchical_question import VisualReference, HierarchicalQuestion
from app.services.ai_validator import ai_validator
from app.core.config import settings

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


@dataclass
class DiagramAnalysis:
    element_id: str
    element_type: str
    description: str
    labels: List[Dict[str, Any]]
    question_context: str
    confidence: float
    requires_vision: bool


class VisualIntelligenceService:
    def __init__(self):
        self.vision_model = settings.NVIDIA_VLM_MODEL
        self.vision_available = ai_validator.is_available()

    def analyze_document_visuals(self, document: UnifiedDocument) -> List[DiagramAnalysis]:
        analyses = []
        for page in document.pages:
            for visual in page.visual_elements:
                analysis = self._analyze_visual_element(visual, page, document)
                if analysis:
                    analyses.append(analysis)
        return analyses

    def _analyze_visual_element(
        self,
        visual: VisualElement,
        page: 'PageContent',
        document: UnifiedDocument,
    ) -> Optional[DiagramAnalysis]:
        if visual.element_type != "diagram" and visual.element_type != "image":
            return None

        nearby_questions = self._find_nearby_questions(visual, document)
        question_context = self._build_question_context(nearby_questions)

        if self.vision_available and visual.image_path:
            description, labels, confidence = self._analyze_with_vision(visual, question_context)
        else:
            description, labels, confidence = self._analyze_heuristic(visual, question_context)

        return DiagramAnalysis(
            element_id=visual.element_id,
            element_type=visual.element_type,
            description=description,
            labels=labels,
            question_context=question_context,
            confidence=confidence,
            requires_vision=self.vision_available,
        )

    def _find_nearby_questions(
        self,
        visual: VisualElement,
        document: UnifiedDocument,
    ) -> List[HierarchicalQuestion]:
        nearby = []
        for q in getattr(document, 'questions', []):
            if visual.page_number in q.source_pages:
                nearby.append(q)
        return nearby

    def _build_question_context(self, questions: List[HierarchicalQuestion]) -> str:
        if not questions:
            return ""
        context_parts = []
        for q in questions[:3]:
            context_parts.append(f"Q{q.display_number}: {q.question_text[:200]}")
        return "\n".join(context_parts)

    def _analyze_with_vision(
        self,
        visual: VisualElement,
        question_context: str,
    ) -> Tuple[str, List[Dict], float]:
        try:
            image_base64 = self._encode_image(visual.image_path)
            if not image_base64:
                return self._analyze_heuristic(visual, question_context)

            prompt = self._build_vision_prompt(question_context)
            response = self._call_vision_model(image_base64, prompt)
            return self._parse_vision_response(response)
        except Exception as e:
            return self._analyze_heuristic(visual, question_context)

    def _encode_image(self, image_path: str) -> Optional[str]:
        if not PIL_AVAILABLE:
            return None
        try:
            with Image.open(image_path) as img:
                img.thumbnail((1024, 1024))
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                return base64.b64encode(buffer.getvalue()).decode()
        except Exception:
            return None

    def _build_vision_prompt(self, question_context: str) -> str:
        return f"""Analyze this educational diagram/image from an examination paper.

QUESTION CONTEXT:
{question_context}

TASKS:
1. Describe what this diagram shows (e.g., "cell structure with labels A, B, C, D", "circuit diagram", "graph of velocity vs time")
2. Identify any visible labels, markers, or annotations (A, B, C, 1, 2, 3, etc.)
3. Determine if this diagram is essential for answering the associated questions
4. Note any text visible in the diagram

RESPOND IN JSON:
{{
  "description": "detailed description",
  "labels": [{{"label": "A", "position": "top-left", "description": "nucleus"}}],
  "is_essential": true/false,
  "confidence": 0.0-1.0
}}"""

    def _call_vision_model(self, image_base64: str, prompt: str) -> str:
        response = ai_validator.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": "You are an expert at analyzing educational diagrams. Output only valid JSON."},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{image_base64}"}
                        },
                    ],
                },
            ],
            temperature=0.1,
            max_tokens=1500,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        return response.choices[0].message.content

    def _parse_vision_response(self, response: str) -> Tuple[str, List[Dict], float]:
        try:
            import json
            import re
            data = json.loads(response)
        except Exception:
            try:
                import re as _re
                obj = _re.search(r"(\{.*\})", response, _re.DOTALL)
                data = json.loads(obj.group(1)) if obj else None
            except Exception:
                data = None
        if not data:
            return ("", [], 0.3)
        try:
            return (
                data.get("description", ""),
                data.get("labels", []),
                data.get("confidence", 0.5),
            )
        except Exception:
            return ("", [], 0.3)

    def _analyze_heuristic(
        self,
        visual: VisualElement,
        question_context: str,
    ) -> Tuple[str, List[Dict], float]:
        desc = visual.description or f"{visual.element_type} on page {visual.page_number}"
        labels = []
        confidence = 0.4

        if visual.metadata.get("drawing_count", 0) > 10:
            desc += " (complex vector diagram)"
            confidence = 0.6

        if "label" in question_context.lower() or "diagram" in question_context.lower():
            confidence += 0.1

        return (desc, labels, min(confidence, 0.8))

    def associate_visuals_to_questions(
        self,
        analyses: List[DiagramAnalysis],
        questions: List[HierarchicalQuestion],
    ) -> List[HierarchicalQuestion]:
        for analysis in analyses:
            for q in questions:
                if analysis.element_id in [v.element_id for v in q.visual_references]:
                    q.visual_references.append(VisualReference(
                        element_id=analysis.element_id,
                        element_type=analysis.element_type,
                        description=analysis.description,
                        page_number=0,
                        bbox=None,
                    ))
                    if analysis.labels:
                        q.metadata["diagram_labels"] = analysis.labels
        return questions


visual_intelligence = VisualIntelligenceService()