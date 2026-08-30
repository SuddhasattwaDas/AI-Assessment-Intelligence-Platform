"""
Handwritten Text Recognition (HTR) Service for Answer Sheets.

Supports multiple OCR engines with handwriting-optimized configurations.
"""
import fitz
import pytesseract
from PIL import Image
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class HTRResult:
    text: str
    confidence: float
    blocks: List[Dict[str, Any]]
    engine: str
    page_number: int


class HTREngine:
    """Base class for HTR engines."""
    
    def extract(self, image: Image.Image, page_num: int) -> HTRResult:
        raise NotImplementedError


class TesseractHTREngine(HTREngine):
    """Tesseract OCR with handwriting-optimized configurations."""
    
    def __init__(self):
        try:
            from app.core.config import settings
            if settings.TESSERACT_CMD:
                pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
        except Exception:
            pass
        # Multiple PSM modes for different handwriting layouts
        self.configs = {
            "single_block": "--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,?!()[]{}:;/-+='\"",
            "sparse_text": "--psm 11 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,?!()[]{}:;/-+='\"",
            "raw_line": "--psm 13 --oem 3",
            "auto": "--psm 4 --oem 3",
        }
    
    def extract(self, image: Image.Image, page_num: int) -> HTRResult:
        best_result = None
        best_confidence = 0.0
        best_text = ""
        best_blocks = []
        
        # Try multiple PSM modes and pick the best
        for name, config in self.configs.items():
            try:
                # Get detailed data with bounding boxes
                data = pytesseract.image_to_data(
                    image,
                    config=config,
                    output_type=pytesseract.Output.DICT
                )
                
                # Calculate average confidence
                confidences = [c for c in data['conf'] if c > 0]
                avg_conf = sum(confidences) / len(confidences) if confidences else 0
                
                # Get text
                text = pytesseract.image_to_string(image, config=config).strip()
                
                if avg_conf > best_confidence and text:
                    best_confidence = avg_conf
                    best_text = text
                    best_result = HTRResult(
                        text=text,
                        confidence=avg_conf / 100.0,
                        blocks=self._parse_blocks(data),
                        engine=f"tesseract_{name}",
                        page_number=page_num,
                    )
            except Exception as e:
                logger.debug(f"Tesseract {name} failed: {e}")
                continue
        
        if best_result:
            return best_result
        
        # Fallback to basic OCR
        try:
            text = pytesseract.image_to_string(image, config="--psm 6")
            return HTRResult(
                text=text.strip(),
                confidence=0.3,
                blocks=[],
                engine="tesseract_fallback",
                page_number=page_num,
            )
        except Exception as e:
            logger.error(f"Tesseract fallback failed: {e}")
            return HTRResult(
                text="",
                confidence=0.0,
                blocks=[],
                engine="tesseract_error",
                page_number=page_num,
            )
    
    def _parse_blocks(self, data: Dict) -> List[Dict]:
        """Parse tesseract data into text blocks with bounding boxes."""
        blocks = []
        n_boxes = len(data['level'])
        
        for i in range(n_boxes):
            if data['level'][i] == 5:  # Block level
                text = data['text'][i].strip()
                if text:
                    x = data['left'][i]
                    y = data['top'][i]
                    w = data['width'][i]
                    h = data['height'][i]
                    blocks.append({
                        "text": text,
                        "confidence": data['conf'][i] / 100.0 if data['conf'][i] > 0 else 0,
                        "bbox": {
                            "x0": x,
                            "y0": y,
                            "x1": x + w,
                            "y1": y + h,
                        },
                        "page": data['page_num'][i] if 'page_num' in data else 1,
                    })
        return blocks


class VLMHTREngine(HTREngine):
    """Vision Language Model for handwriting recognition (using AI validator)."""
    
    def __init__(self):
        from app.services.ai_validator import ai_validator
        self.ai_validator = ai_validator
        self.available = ai_validator.is_available()
    
    @staticmethod
    def _parse_json(content: str) -> Dict[str, Any]:
        """Parse LLM output that may be wrapped in markdown or reasoning text."""
        import json
        import re
        if not content:
            raise ValueError("empty LLM response")
        text = content.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        code_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if code_block:
            return json.loads(code_block.group(1))
        obj = re.search(r"(\{.*\})", text, re.DOTALL)
        if obj:
            return json.loads(obj.group(1))
        raise ValueError(f"not JSON: {content[:200]}")
    
    def extract(self, image: Image.Image, page_num: int) -> HTRResult:
        if not self.available:
            return HTRResult(
                text="",
                confidence=0.0,
                blocks=[],
                engine="vlm_unavailable",
                page_number=page_num,
            )
        
        try:
            import base64
            import io
            
            # Resize image if too large
            img = image.copy()
            img.thumbnail((1536, 1536))
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            prompt = """Extract all handwritten text from this answer sheet page. 
            Focus on:
            1. Question numbers (1, 2, 11(a), 11(b), etc.)
            2. Answer content
            3. Any diagrams or labels
            
            Return JSON with:
            {
              "text": "full extracted text",
              "question_answers": [
                {"question_number": 1, "answer": "answer text", "bbox": [x0,y0,x1,y1]}
              ],
              "confidence": 0.0-1.0
            }"""
            
            response = self.ai_validator.client.chat.completions.create(
                model=self.ai_validator.model,
                messages=[
                    {"role": "system", "content": "You are an expert at reading handwritten answer sheets. Extract text accurately."},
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
                max_tokens=2000,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            
            result = response.choices[0].message.content
            import json
            data = self._parse_json(result)
            
            # Parse VLM response and extract bounding boxes
            blocks = []
            for qa in data.get("question_answers", []):
                bbox = qa.get("bbox")
                if bbox and len(bbox) == 4:
                    x0, y0, x1, y1 = bbox
                    blocks.append({
                        "text": f"Q{qa['question_number']}: {qa['answer']}",
                        "confidence": data.get("confidence", 0.7),
                        "bbox": {
                            "x0": x0,
                            "y0": y0,
                            "x1": x1,
                            "y1": y1,
                        },
                        "page": page_num,
                    })
            
            return HTRResult(
                text=data.get("text", ""),
                confidence=data.get("confidence", 0.7),
                blocks=blocks,
                engine="vlm_htr",
                page_number=page_num,
            )
        except Exception as e:
            logger.error(f"VLM HTR failed: {e}")
            return HTRResult(
                text="",
                confidence=0.0,
                blocks=[],
                engine="vlm_error",
                page_number=page_num,
            )


class HTRService:
    """Main HTR service coordinating multiple engines."""
    
    def __init__(self):
        self.tesseract = TesseractHTREngine()
        self.vlm = VLMHTREngine()
        self.use_vlm = False  # Can be enabled via config
    
    def process_page(self, image: Image.Image, page_num: int) -> HTRResult:
        """Process a single page with the best available engine."""
        # Try VLM first if available (better for handwriting)
        if self.use_vlm and self.vlm.available:
            result = self.vlm.extract(image, page_num)
            if result.confidence > 0.6:
                return result
        
        # Fallback to Tesseract
        return self.tesseract.extract(image, page_num)
    
    def process_pdf(self, pdf_path: str) -> List[HTRResult]:
        """Process entire PDF with HTR."""
        results = []
        doc = fitz.open(pdf_path)
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            result = self.process_page(image, page_num + 1)
            results.append(result)
            logger.info(f"Page {page_num + 1}: {result.engine} - confidence {result.confidence:.2f}")
        
        doc.close()
        return results
    
    def extract_answers_with_regions(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract answers with bounding box regions for highlighting."""
        results = self.process_pdf(pdf_path)
        
        all_answers = []
        for result in results:
            # Parse text for question-answer patterns
            answers = self._parse_answers(result.text, result.page_number)
            for ans in answers:
                ans["page"] = result.page_number
                ans["engine"] = result.engine
                ans["confidence"] = result.confidence
            all_answers.extend(answers)
        
        return all_answers
    
    def _parse_answers(self, text: str, page_num: int) -> List[Dict[str, Any]]:
        """Parse extracted text for question-answer pairs."""
        import re
        answers = []
        
        patterns = [
            r"(?:^|\n)\s*(\d{1,3})[\.\)]\s*(.+?)(?=\n\s*\d{1,3}[\.\)]|\n\s*[A-Z]\.|\Z)",
            r"(?:^|\n)\s*Q(?:uestion)?\s*(\d{1,3})[\.\):\-]\s*(.+?)(?=\n\s*Q\d|\Z)",
            r"(?:^|\n)\s*(\d{1,3})[\.\)]\s*([A-D])\s*$",  # MCQ answers like "1. A"
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            for match in matches:
                q_num = int(match.group(1))
                answer = match.group(2).strip() if len(match.groups()) > 1 else match.group(1).strip()
                
                if answer and len(answer) > 1:
                    # Only include bbox if we have actual coordinates from VLM
                    # Otherwise, omit bbox - frontend will handle missing regions gracefully
                    answer_regions = []
                    bbox = None
                    # Only add region if VLM provided actual coordinates
                    # For regex-based extraction, we don't have reliable coordinates
                    
                    ans = {
                        "question_number": str(q_num),  # String as required
                        "text": answer,
                        "page": page_num,
                        "raw_match": match.group(0),
                        "confidence": 0.5,
                        "answer_regions": answer_regions,  # Empty for regex-based
                        "source_pages": [page_num],
                        "spans_pages": False,
                    }
                    answers.append(ans)
        
        return answers


# Singleton instance
htr_service = HTRService()