import uuid
import time
import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from pathlib import Path

from app.domain.unified_document import UnifiedDocument
from app.domain.hierarchical_question import AssessmentStructure
from app.services.document_classifier import document_classifier, DocumentClassificationResult
from app.services.layout_analyzer import layout_analyzer
from app.services.text_normalizer import text_normalizer
from app.services.structural_extractor import structural_extractor
from app.services.ai_validator import ValidationResult
from app.services.confidence_engine import confidence_engine, consistency_checker
from app.services.visual_intelligence import visual_intelligence, DiagramAnalysis
from app.services.answer_intelligence import answer_intelligence, AnswerResult
from app.services.mapping_service import map_answers, convert_bbox
from app.services.htr_service import htr_service
from app.core.config import settings

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    CLASSIFYING = "classifying"
    NORMALIZING = "normalizing"
    EXTRACTING = "extracting"
    VALIDATING = "validating"
    VISUAL_ANALYSIS = "visual_analysis"
    ANSWERING = "answering"
    FINALIZING = "finalizing"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REVIEW_REQUIRED = "review_required"


class JobStage(str, Enum):
    UPLOAD = "upload"
    CLASSIFICATION = "classification"
    NORMALIZATION = "normalization"
    LAYOUT_ANALYSIS = "layout_analysis"
    TEXT_NORMALIZATION = "text_normalization"
    STRUCTURAL_EXTRACTION = "structural_extraction"
    AI_VALIDATION = "ai_validation"
    CONFIDENCE_SCORING = "confidence_scoring"
    CONSISTENCY_CHECK = "consistency_check"
    VISUAL_ANALYSIS = "visual_analysis"
    
    # Answer sheet processing stages
    ANSWER_SHEET_NORMALIZATION = "answer_sheet_normalization"
    ANSWER_SHEET_LAYOUT_ANALYSIS = "answer_sheet_layout_analysis"
    ANSWER_SHEET_TEXT_NORMALIZATION = "answer_sheet_text_normalization"
    ANSWER_EXTRACTION = "answer_extraction"
    ANSWER_MAPPING = "answer_mapping"
    
    ANSWER_GENERATION = "answer_generation"
    GRADING = "grading"
    FINALIZATION = "finalization"


@dataclass
class StageResult:
    stage: JobStage
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProcessingJob:
    job_id: str
    assessment_id: str
    question_paper_path: str
    answer_sheet_path: Optional[str] = None
    title: Optional[str] = None
    subject: Optional[str] = None

    status: JobStatus = JobStatus.PENDING
    current_stage: Optional[JobStage] = None
    progress: float = 0.0
    stages: List[StageResult] = field(default_factory=list)

    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    classification_result: Optional[DocumentClassificationResult] = None
    question_document: Optional[UnifiedDocument] = None
    answer_document: Optional[UnifiedDocument] = None
    assessment_structure: Optional[AssessmentStructure] = None
    visual_analyses: List[DiagramAnalysis] = field(default_factory=list)
    answer_results: List[AnswerResult] = field(default_factory=list)
    validation_results: List[ValidationResult] = field(default_factory=list)
    
    # Answer sheet processing results
    answer_sheet_document: Optional[UnifiedDocument] = None
    extracted_answers: List[Dict[str, Any]] = field(default_factory=list)
    answer_mappings: List[Dict[str, Any]] = field(default_factory=list)
    grading_result: Optional[Dict[str, Any]] = None

    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


class JobManager:
    STAGE_WEIGHTS = {
        JobStage.UPLOAD: 0.03,
        JobStage.CLASSIFICATION: 0.03,
        JobStage.NORMALIZATION: 0.08,
        JobStage.LAYOUT_ANALYSIS: 0.08,
        JobStage.TEXT_NORMALIZATION: 0.04,
        JobStage.STRUCTURAL_EXTRACTION: 0.15,
        JobStage.AI_VALIDATION: 0.10,
        JobStage.CONFIDENCE_SCORING: 0.03,
        JobStage.CONSISTENCY_CHECK: 0.03,
        JobStage.VISUAL_ANALYSIS: 0.07,
        # Answer sheet processing
        JobStage.ANSWER_SHEET_NORMALIZATION: 0.08,
        JobStage.ANSWER_SHEET_LAYOUT_ANALYSIS: 0.07,
        JobStage.ANSWER_SHEET_TEXT_NORMALIZATION: 0.03,
        JobStage.ANSWER_EXTRACTION: 0.10,
        JobStage.ANSWER_MAPPING: 0.10,
        JobStage.ANSWER_GENERATION: 0.03,
        JobStage.GRADING: 0.05,
        JobStage.FINALIZATION: 0.03,
    }

    def __init__(self):
        self.jobs: Dict[str, ProcessingJob] = {}
        self.max_concurrent = settings.MAX_CONCURRENT_PROCESSING
        self._running_jobs = 0

    def create_job(
        self,
        assessment_id: str,
        question_paper_path: str,
        answer_sheet_path: Optional[str] = None,
        title: Optional[str] = None,
        subject: Optional[str] = None,
    ) -> ProcessingJob:
        job_id = str(uuid.uuid4())
        job = ProcessingJob(
            job_id=job_id,
            assessment_id=assessment_id,
            question_paper_path=question_paper_path,
            answer_sheet_path=answer_sheet_path,
            title=title,
            subject=subject,
        )
        self.jobs[job_id] = job
        return job

    def get_job(self, job_id: str) -> Optional[ProcessingJob]:
        return self.jobs.get(job_id)

    def get_job_by_assessment(self, assessment_id: str) -> Optional[ProcessingJob]:
        for job in self.jobs.values():
            if job.assessment_id == assessment_id:
                return job
        return None

    async def process_job(self, job_id: str) -> ProcessingJob:
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        if self._running_jobs >= self.max_concurrent:
            job.status = JobStatus.PENDING
            return job

        self._running_jobs += 1
        job.status = JobStatus.CLASSIFYING
        job.started_at = datetime.utcnow()

        try:
            await self._run_pipeline(job)
            job.status = JobStatus.COMPLETED
        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}", exc_info=True)
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            if job.retry_count < job.max_retries:
                job.retry_count += 1
                await asyncio.sleep(2 ** job.retry_count)
                return await self.process_job(job_id)
        finally:
            job.completed_at = datetime.utcnow()
            self._running_jobs -= 1

        return job

    async def _run_pipeline(self, job: ProcessingJob):
        pipeline = [
            (JobStage.CLASSIFICATION, self._stage_classification),
            (JobStage.NORMALIZATION, self._stage_normalization),
            (JobStage.LAYOUT_ANALYSIS, self._stage_layout_analysis),
            (JobStage.TEXT_NORMALIZATION, self._stage_text_normalization),
            (JobStage.STRUCTURAL_EXTRACTION, self._stage_structural_extraction),
            (JobStage.AI_VALIDATION, self._stage_ai_validation),
            (JobStage.CONFIDENCE_SCORING, self._stage_confidence_scoring),
            (JobStage.CONSISTENCY_CHECK, self._stage_consistency_check),
            (JobStage.VISUAL_ANALYSIS, self._stage_visual_analysis),
            # Answer sheet processing (only if answer sheet provided)
            (JobStage.ANSWER_SHEET_NORMALIZATION, self._stage_answer_sheet_normalization),
            (JobStage.ANSWER_SHEET_LAYOUT_ANALYSIS, self._stage_answer_sheet_layout_analysis),
            (JobStage.ANSWER_SHEET_TEXT_NORMALIZATION, self._stage_answer_sheet_text_normalization),
            (JobStage.ANSWER_EXTRACTION, self._stage_answer_extraction),
            (JobStage.ANSWER_MAPPING, self._stage_answer_mapping),
            (JobStage.ANSWER_GENERATION, self._stage_answer_generation),
            (JobStage.GRADING, self._stage_grading),
            (JobStage.FINALIZATION, self._stage_finalization),
        ]

        for stage, handler in pipeline:
            # Skip answer sheet stages if no answer sheet provided
            if stage in (
                JobStage.ANSWER_SHEET_NORMALIZATION,
                JobStage.ANSWER_SHEET_LAYOUT_ANALYSIS,
                JobStage.ANSWER_SHEET_TEXT_NORMALIZATION,
                JobStage.ANSWER_EXTRACTION,
                JobStage.ANSWER_MAPPING,
            ) and not job.answer_sheet_path:
                continue
            
            job.current_stage = stage
            job.status = self._stage_to_status(stage)
            await self._execute_stage(job, stage, handler)
            self._update_progress(job)

    async def _execute_stage(self, job: ProcessingJob, stage: JobStage, handler: Callable):
        stage_result = StageResult(
            stage=stage,
            status="running",
            started_at=datetime.utcnow(),
        )
        job.stages.append(stage_result)

        try:
            result = await handler(job)
            stage_result.status = "completed"
            stage_result.output = result
        except Exception as e:
            stage_result.status = "failed"
            stage_result.error = str(e)
            logger.error(f"Stage {stage.value} failed for job {job.job_id}: {e}")
            raise
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.duration_ms = (
                stage_result.completed_at - stage_result.started_at
            ).total_seconds() * 1000

    def _update_progress(self, job: ProcessingJob):
        completed_weight = sum(
            self.STAGE_WEIGHTS.get(s.stage, 0)
            for s in job.stages
            if s.status == "completed"
        )
        job.progress = min(round(completed_weight * 100, 1), 100.0)

    def _stage_to_status(self, stage: JobStage) -> JobStatus:
        mapping = {
            JobStage.CLASSIFICATION: JobStatus.CLASSIFYING,
            JobStage.NORMALIZATION: JobStatus.NORMALIZING,
            JobStage.LAYOUT_ANALYSIS: JobStatus.EXTRACTING,
            JobStage.TEXT_NORMALIZATION: JobStatus.EXTRACTING,
            JobStage.STRUCTURAL_EXTRACTION: JobStatus.EXTRACTING,
            JobStage.AI_VALIDATION: JobStatus.VALIDATING,
            JobStage.CONFIDENCE_SCORING: JobStatus.VALIDATING,
            JobStage.CONSISTENCY_CHECK: JobStatus.VALIDATING,
            JobStage.VISUAL_ANALYSIS: JobStatus.VISUAL_ANALYSIS,
            JobStage.ANSWER_SHEET_NORMALIZATION: JobStatus.NORMALIZING,
            JobStage.ANSWER_SHEET_LAYOUT_ANALYSIS: JobStatus.EXTRACTING,
            JobStage.ANSWER_SHEET_TEXT_NORMALIZATION: JobStatus.EXTRACTING,
            JobStage.ANSWER_EXTRACTION: JobStatus.EXTRACTING,
            JobStage.ANSWER_MAPPING: JobStatus.VALIDATING,
            JobStage.ANSWER_GENERATION: JobStatus.ANSWERING,
            JobStage.GRADING: JobStatus.VALIDATING,
            JobStage.FINALIZATION: JobStatus.FINALIZING,
        }
        return mapping.get(stage, JobStatus.EXTRACTING)

    async def _stage_classification(self, job: ProcessingJob) -> Dict[str, Any]:
        result = document_classifier.classify(job.question_paper_path)
        job.classification_result = result
        return {
            "document_type": result.document_type.value,
            "extraction_strategy": result.extraction_strategy.value,
            "confidence": result.confidence,
            "reasoning": result.reasoning,
        }

    async def _stage_normalization(self, job: ProcessingJob) -> Dict[str, Any]:
        from app.services.document_normalizer import document_normalizer

        question_doc = document_normalizer.normalize_document(
            job.question_paper_path,
            job.assessment_id,
            "question_paper",
        )
        job.question_document = self._convert_to_unified_document(question_doc, "question_paper", job.assessment_id)

        if job.answer_sheet_path:
            answer_doc = document_normalizer.normalize_document(
                job.answer_sheet_path,
                job.assessment_id,
                "answer_sheet",
            )
            job.answer_document = self._convert_to_unified_document(answer_doc, "answer_sheet", job.assessment_id)

        return {
            "question_pages": len(job.question_document.pages),
            "answer_pages": len(job.answer_document.pages) if job.answer_document else 0,
        }

    def _convert_to_unified_document(self, doc, doc_type: str, assessment_id: str) -> UnifiedDocument:
        from app.domain.unified_document import UnifiedDocument, PageContent, ExtractionStrategy

        pages = []
        for page in doc.pages:
            pages.append(PageContent(
                page_number=page.page_number,
                width=page.width,
                height=page.height,
                image_path=page.image_path,
                extraction_method=ExtractionStrategy.NATIVE,
            ))

        return UnifiedDocument(
            document_id=f"{doc_type}_{assessment_id}",
            original_filename=doc.filename,
            document_type=self._infer_document_type(doc_type),
            extraction_strategy=ExtractionStrategy.NATIVE,
            pages=pages,
        )

    def _infer_document_type(self, doc_type: str):
        from app.domain.unified_document import DocumentType
        return DocumentType.DIGITAL

    async def _stage_layout_analysis(self, job: ProcessingJob) -> Dict[str, Any]:
        import fitz

        doc = fitz.open(job.question_paper_path)
        for page_content in job.question_document.pages:
            page = doc[page_content.page_number - 1]
            analyzed = layout_analyzer.analyze_page(page, page_content.page_number, page_content.image_path)
            page_content.blocks = analyzed.blocks
            page_content.visual_elements = analyzed.visual_elements
            page_content.text = analyzed.text
        doc.close()

        return {
            "total_blocks": sum(len(p.blocks) for p in job.question_document.pages),
            "total_visual_elements": sum(len(p.visual_elements) for p in job.question_document.pages),
        }

    async def _stage_text_normalization(self, job: ProcessingJob) -> Dict[str, Any]:
        result = text_normalizer.normalize_document(job.question_document.pages)
        return {
            "removed_blocks": result.removed_blocks,
            "merged_blocks": result.merged_blocks,
            "fixed_line_breaks": result.fixed_line_breaks,
        }

    async def _stage_structural_extraction(self, job: ProcessingJob) -> Dict[str, Any]:
        structure = structural_extractor.extract_structure(job.question_document)
        structure.assessment_id = job.assessment_id
        job.assessment_structure = structure
        return {
            "total_questions": structure.total_questions,
            "total_marks": structure.total_marks,
            "sections": len(structure.sections),
        }

    async def _stage_ai_validation(self, job: ProcessingJob) -> Dict[str, Any]:
        """Skip AI validation - use rule-based confidence only."""
        logger.info("Skipping AI validation - using rule-based confidence only")
        
        for question in job.assessment_structure.questions:
            # Rule-based confidence adjustment
            question.ai_validation_confidence = question.confidence
        
        return {
            "questions_validated": len(job.assessment_structure.questions),
            "corrections_made": 0,
            "assessment_valid": True,
            "skipped": True,
            "reason": "AI validation disabled - using rule-based confidence only",
        }

    async def _stage_confidence_scoring(self, job: ProcessingJob) -> Dict[str, Any]:
        for question in job.assessment_structure.questions:
            breakdown = confidence_engine.calculate_question_confidence(
                question,
                job.assessment_structure.questions,
                job.question_document,
            )
            confidence_engine.update_question_confidence(question, breakdown)

        assessment_confidence = confidence_engine.calculate_assessment_confidence(job.assessment_structure)
        return assessment_confidence

    async def _stage_consistency_check(self, job: ProcessingJob) -> Dict[str, Any]:
        result = consistency_checker.check_assessment(job.assessment_structure)
        if not result["valid"]:
            job.status = JobStatus.REVIEW_REQUIRED
        return result

    async def _stage_visual_analysis(self, job: ProcessingJob) -> Dict[str, Any]:
        analyses = visual_intelligence.analyze_document_visuals(job.question_document)
        job.visual_analyses = analyses

        job.assessment_structure.questions = visual_intelligence.associate_visuals_to_questions(
            analyses,
            job.assessment_structure.questions,
        )

        return {
            "visual_elements_analyzed": len(analyses),
            "questions_with_visuals": sum(1 for q in job.assessment_structure.questions if q.visual_references),
        }

    async def _stage_answer_sheet_normalization(self, job: ProcessingJob) -> Dict[str, Any]:
        from app.services.document_normalizer import document_normalizer

        answer_doc = document_normalizer.normalize_document(
            job.answer_sheet_path,
            job.assessment_id,
            "answer_sheet",
        )
        job.answer_sheet_document = self._convert_to_unified_document(answer_doc, "answer_sheet", job.assessment_id)

        return {
            "answer_pages": len(job.answer_sheet_document.pages),
        }

    async def _stage_answer_sheet_layout_analysis(self, job: ProcessingJob) -> Dict[str, Any]:
        import fitz

        doc = fitz.open(job.answer_sheet_path)
        for page_content in job.answer_sheet_document.pages:
            page = doc[page_content.page_number - 1]
            analyzed = layout_analyzer.analyze_page(page, page_content.page_number, page_content.image_path)
            page_content.blocks = analyzed.blocks
            page_content.visual_elements = analyzed.visual_elements
            page_content.text = analyzed.text
        doc.close()

        return {
            "total_blocks": sum(len(p.blocks) for p in job.answer_sheet_document.pages),
            "total_visual_elements": sum(len(p.visual_elements) for p in job.answer_sheet_document.pages),
        }

    async def _stage_answer_sheet_text_normalization(self, job: ProcessingJob) -> Dict[str, Any]:
        result = text_normalizer.normalize_document(job.answer_sheet_document.pages)
        return {
            "removed_blocks": result.removed_blocks,
            "merged_blocks": result.merged_blocks,
            "fixed_line_breaks": result.fixed_line_breaks,
        }

    async def _stage_answer_extraction(self, job: ProcessingJob) -> Dict[str, Any]:
        from app.services.answer_extraction_service import AnswerExtractionService
        
        # First, try HTR on the original PDF for better handwriting recognition
        htr_answers = []
        if job.answer_sheet_path:
            htr_results = htr_service.extract_answers_with_regions(job.answer_sheet_path)
            for ans in htr_results:
                # Use bbox from HTR result if available, otherwise omit
                # HTR service now only includes bboxes when VLM provides actual coordinates
                answer_regions = ans.get("answer_regions", [])
                
                htr_answers.append({
                    "question_number": ans["question_number"],
                    "text": ans["text"],
                    "confidence": ans.get("confidence", 0.5),
                    "answer_regions": answer_regions,
                    "source_pages": [ans.get("page", 1)],
                    "spans_pages": False,
                    "engine": ans.get("engine", "htr"),
                })
        
        # Also use the existing block-based extraction
        answer_service = AnswerExtractionService()
        block_answers = answer_service.extract_answers_with_regions(job.answer_sheet_document)
        
        # Merge HTR and block-based answers (prefer HTR for handwriting)
        merged_answers = self._merge_answer_sources(htr_answers, block_answers)
        job.extracted_answers = merged_answers
        
        return {
            "answers_extracted": len(merged_answers),
            "questions_with_answers": len(set(a["question_number"] for a in merged_answers)),
            "htr_answers": len(htr_answers),
            "block_answers": len(block_answers),
        }

    def _merge_answer_sources(self, htr_answers: List[Dict], block_answers: List[Dict]) -> List[Dict]:
        """Merge HTR and block-based answers, preferring HTR for handwriting."""
        # Create lookup by question number
        htr_by_q = {a["question_number"]: a for a in htr_answers}
        block_by_q = {a["question_number"]: a for a in block_answers}
        
        all_q_nums = set(htr_by_q.keys()) | set(block_by_q.keys())
        merged_answers = []
        
        for q_num in all_q_nums:
            htr_ans = htr_by_q.get(q_num)
            block_ans = block_by_q.get(q_num)
            
            if htr_ans and block_ans:
                # Prefer HTR for handwriting, but combine regions
                merged = htr_ans.copy()
                # Add block regions as additional visual regions
                merged["answer_regions"].extend(block_ans.get("answer_regions", []))
                merged["confidence"] = max(htr_ans.get("confidence", 0), block_ans.get("confidence", 0))
                merged["source"] = "htr+block"
                merged_answers.append(merged)
            elif htr_ans:
                merged_answers.append({**htr_ans, "source": "htr"})
            elif block_ans:
                merged_answers.append({**block_ans, "source": "block"})
        
        return merged_answers

    async def _stage_answer_mapping(self, job: ProcessingJob) -> Dict[str, Any]:
        questions = [q.to_dict() for q in job.assessment_structure.questions]
        mappings_result = map_answers(questions, job.extracted_answers)
        mappings = mappings_result.get("mapped_answers", [])
        job.answer_mappings = mappings
        
        # Also build visual regions for highlighting
        visual_regions = self._build_visual_regions(job.answer_mappings, job.answer_sheet_document)
        
        return {
            "mappings_created": len(mappings),
            "answers_mapped": sum(1 for m in mappings if m.get("answer_found")),
            "unmatched_questions": sum(1 for m in mappings if not m.get("answer_found")),
            "visual_regions": len(visual_regions),
        }

    def _build_visual_regions(self, mappings: List[Dict], answer_doc: Optional[UnifiedDocument]) -> List[Dict]:
        """Build visual regions for frontend highlighting.
        
        Only includes regions with valid bounding boxes (not full-page fallbacks).
        Regions without valid bboxes are excluded from visual highlighting.
        """
        regions = []
        if not answer_doc:
            return regions
            
        for mapping in mappings:
            if not mapping.get("answer_found"):
                continue
            
            # Find the blocks that correspond to this answer
            answer_regions = mapping.get("answer_regions", [])
            for region in answer_regions:
                bbox = region.get("bbox", {})
                # Convert bbox to x0,y0,x1,y1 format
                if "x" in bbox and "width" in bbox:
                    x = bbox.get("x", 0)
                    y = bbox.get("y", 0)
                    w = bbox.get("width", 0)
                    h = bbox.get("height", 0)
                    if w > 0 and h > 0:
                        bbox = {"x0": x, "y0": y, "x1": x + w, "y1": y + h}
                    else:
                        # Skip regions with invalid/zero dimensions
                        continue
                elif "x0" not in bbox or "x1" not in bbox or "y0" not in bbox or "y1" not in bbox:
                    # Skip regions without valid bbox coordinates
                    continue
                
                # Validate bbox has reasonable dimensions
                if bbox.get("x1", 0) <= bbox.get("x0", 0) or bbox.get("y1", 0) <= bbox.get("y0", 0):
                    continue
                
                # Check if page dimensions are available
                page_width = region.get("page_width")
                page_height = region.get("page_height")
                
                regions.append({
                    "question_number": str(mapping["question_number"]),
                    "page": region.get("page"),
                    "bbox": bbox,
                    "text_preview": mapping.get("mapped_answer", "")[:100],
                    "page_width": page_width,
                    "page_height": page_height,
                })
        
        return regions

    async def _stage_answer_generation(self, job: ProcessingJob) -> Dict[str, Any]:
        answers = answer_intelligence.generate_all_answers(
            job.assessment_structure.questions,
            job.question_document,
        )
        job.answer_results = answers
        return {
            "answers_generated": len(answers),
            "avg_confidence": sum(a.confidence for a in answers) / len(answers) if answers else 0,
        }

    async def _stage_grading(self, job: ProcessingJob) -> Dict[str, Any]:
        from app.services.grading_service import grading_service
        
        questions = job.assessment_structure.to_dict().get("questions", [])
        mappings = job.answer_mappings
        
        grading_result = grading_service.grade_assessment(
            job.assessment_id,
            questions,
            mappings
        )
        
        job.grading_result = grading_result
        
        return {
            "total_questions": grading_result.get("total_questions", 0),
            "total_score": grading_result.get("total_score", 0),
            "max_score": grading_result.get("max_score", 0),
            "percentage": grading_result.get("percentage", 0),
            "grade": grading_result.get("summary", {}).get("grade", "N/A"),
        }

    async def _stage_finalization(self, job: ProcessingJob) -> Dict[str, Any]:
        from app.services.assessment_store import assessment_store

        # Build visual regions for highlighting
        visual_regions = self._build_visual_regions(job.answer_mappings, job.answer_sheet_document)

        def serialize_answer_result(a: AnswerResult) -> Dict[str, Any]:
            return {
                "question_id": a.question_id,
                "question_number": a.question_number,
                "text": a.answer_content,
                "answer_content": a.answer_content,
                "answer_format": a.answer_format,
                "confidence": a.confidence,
                "marks_allocated": a.marks_allocated,
                "key_points": a.key_points,
                "requires_diagram": a.requires_diagram,
                "diagram_description": a.diagram_description,
                "validation_status": a.validation_status,
            }

        def serialize_diagram_analysis(a: DiagramAnalysis) -> Dict[str, Any]:
            return {
                "element_id": a.element_id,
                "element_type": a.element_type,
                "description": a.description,
                "labels": a.labels,
                "question_context": a.question_context,
                "confidence": a.confidence,
                "requires_vision": a.requires_vision,
            }

        final_data = {
            "assessment_id": job.assessment_id,
            "job_id": job.job_id,
            "title": job.title or job.assessment_structure.title,
            "subject": job.subject or job.assessment_structure.subject,
            "structure": job.assessment_structure.to_dict(),
            "answers": [serialize_answer_result(a) for a in job.answer_results],
            "extracted_answers": job.extracted_answers,
            "mappings": job.answer_mappings,
            "visual_regions": visual_regions,
            "visual_analyses": [serialize_diagram_analysis(a) for a in job.visual_analyses],
            "confidence_summary": confidence_engine.calculate_assessment_confidence(job.assessment_structure),
            "consistency_check": consistency_checker.check_assessment(job.assessment_structure),
            "grading_result": job.grading_result,
            "processing_stages": [
                {
                    "stage": s.stage.value,
                    "status": s.status,
                    "duration_ms": s.duration_ms,
                }
                for s in job.stages
            ],
            "completed_at": datetime.utcnow().isoformat(),
        }

        assessment_store.update(job.assessment_id, {
            "status": "completed",
            "final_result": final_data,
            "completed_at": datetime.utcnow().isoformat(),
        })

        return final_data


job_manager = JobManager()