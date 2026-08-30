import uuid
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app.services.job_manager import job_manager, JobStatus
from app.services.assessment_store import assessment_store
from app.core.config import settings
from app.schemas.api import (
    AssessmentCreateRequest,
    AssessmentCreateResponse,
    AssessmentDetailResponse,
    AssessmentStatusResponse,
    AssessmentListResponse,
    ProcessAssessmentRequest,
    AssessmentBase,
)

router = APIRouter(
    prefix="/assessments",
    tags=["Assessments"],
)


# Specific routes MUST come before the generic /{assessment_id} route
@router.get("/{assessment_id}/answer-sheet/pdf")
async def get_answer_sheet_pdf(assessment_id: str, page: Optional[int] = None):
    """Serve the uploaded answer sheet PDF for viewing."""
    from fastapi.responses import FileResponse
    from pathlib import Path
    from app.core.config import settings, BASE_DIR
    
    # Determine PDF path - check multiple locations
    pdf_path = None
    
    # 1. Check job's normalized path
    job = job_manager.get_job_by_assessment(assessment_id)
    if job and job.answer_sheet_path:
        normalized_path = Path(job.answer_sheet_path).parent / "answer_sheet_normalized.pdf"
        if normalized_path.exists():
            pdf_path = str(normalized_path)
        else:
            pdf_path = job.answer_sheet_path
    
    # 2. Check storage/uploads (new location)
    if not pdf_path:
        upload_dir = Path(settings.UPLOAD_DIR) / assessment_id
        normalized_path = upload_dir / "answer_sheet_normalized.pdf"
        original_path = upload_dir / "answer_sheet.pdf"
        
        if normalized_path.exists():
            pdf_path = str(normalized_path)
        elif original_path.exists():
            pdf_path = str(original_path)
    
    # 3. Check legacy uploads directory (backend/uploads)
    if not pdf_path:
        legacy_upload_dir = BASE_DIR / "uploads" / assessment_id
        normalized_path = legacy_upload_dir / "answer_sheet_normalized.pdf"
        original_path = legacy_upload_dir / "answer_sheet.pdf"
        
        if normalized_path.exists():
            pdf_path = str(normalized_path)
        elif original_path.exists():
            pdf_path = str(original_path)
    
    # 4. Check storage/assessments (assessment store location)
    if not pdf_path:
        assessments_dir = Path(settings.ASSESSMENTS_DIR) / assessment_id
        normalized_path = assessments_dir / "answer_sheet_normalized.pdf"
        original_path = assessments_dir / "answer_sheet.pdf"
        
        if normalized_path.exists():
            pdf_path = str(normalized_path)
        elif original_path.exists():
            pdf_path = str(original_path)
    
    if not pdf_path or not Path(pdf_path).exists():
        raise HTTPException(status_code=404, detail="Answer sheet PDF not found")
    
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename="answer_sheet.pdf"
    )


@router.get("/{assessment_id}/questions")
async def get_questions(assessment_id: str):
    """Get extracted questions."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    final_result = assessment.get("final_result", {})
    structure = final_result.get("structure", {})
    
    if not structure:
        job = job_manager.get_job_by_assessment(assessment_id)
        if job and job.assessment_structure:
            structure = job.assessment_structure.to_dict()
    
    return {
        "assessment_id": assessment_id,
        "questions": structure.get("questions", []),
        "total": structure.get("total_questions", 0),
    }


@router.get("/{assessment_id}/answers")
async def get_answers(assessment_id: str):
    """Get extracted answers."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    final_result = assessment.get("final_result", {})
    answers = final_result.get("answers", [])
    
    return {
        "assessment_id": assessment_id,
        "answers": answers,
        "total": len(answers),
    }


@router.get("/{assessment_id}/mappings")
async def get_mappings(assessment_id: str):
    """Get question-answer mappings with regions."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    final_result = assessment.get("final_result", {})
    mappings = final_result.get("mappings", [])
    
    return {
        "assessment_id": assessment_id,
        "mappings": mappings,
        "total": len(mappings),
    }


@router.get("/{assessment_id}/visual-regions")
async def get_visual_regions(assessment_id: str):
    """Get exact visual regions for answer highlighting."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    final_result = assessment.get("final_result", {})
    mappings = final_result.get("mappings", [])
    
    # Extract visual regions from mappings
    regions = []
    for mapping in mappings:
        if "visual_regions" in mapping:
            regions.extend(mapping["visual_regions"])
        elif "answer_regions" in mapping:
            regions.extend(mapping["answer_regions"])
    
    return {
        "assessment_id": assessment_id,
        "regions": regions,
        "total": len(regions),
    }


@router.get("/{assessment_id}/grade")
async def get_grading(assessment_id: str):
    """Get grading result."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    final_result = assessment.get("final_result", {})
    grading_result = final_result.get("grading_result")
    
    if grading_result:
        return grading_result
    
    return {"message": "Grading not yet available for this assessment", "assessment_id": assessment_id}


@router.get("/{assessment_id}/status", response_model=AssessmentStatusResponse)
async def get_assessment_status(assessment_id: str):
    """Get processing status."""
    job = job_manager.get_job_by_assessment(assessment_id)
    if not job:
        assessment = assessment_store.get(assessment_id)
        if not assessment:
            raise HTTPException(status_code=404, detail="Assessment not found")
        return AssessmentStatusResponse(
            assessment_id=assessment_id,
            status=assessment.get("status", "unknown"),
            progress=0.0,
        )

    return AssessmentStatusResponse(
        assessment_id=job.assessment_id,
        job_id=job.job_id,
        status=job.status.value,
        progress=job.progress,
        current_stage=job.current_stage.value if job.current_stage else None,
        error_message=job.error_message,
    )


@router.get("/{assessment_id}", response_model=AssessmentDetailResponse)
async def get_assessment(assessment_id: str):
    """Get assessment with full results."""
    from datetime import datetime
    
    assessment = assessment_store.get(assessment_id)
    
    # If not in memory, try to load from disk
    if not assessment:
        from pathlib import Path
        from app.core.config import settings, BASE_DIR
        import json
        
        # Check storage/assessments
        assessments_dir = Path(settings.ASSESSMENTS_DIR) / assessment_id
        metadata_path = assessments_dir / "metadata.json"
        final_result_path = assessments_dir / "final_result.json"
        
        if metadata_path.exists():
            with open(metadata_path) as f:
                assessment = json.load(f)
            # Load final_result if exists
            if final_result_path.exists():
                with open(final_result_path) as f:
                    assessment["final_result"] = json.load(f)
            assessment_store._assessments[assessment_id] = assessment
        else:
            # Check legacy uploads directory
            legacy_upload_dir = BASE_DIR / "uploads" / assessment_id
            if legacy_upload_dir.exists():
                # Create minimal assessment from legacy data
                assessment = {
                    "id": assessment_id,
                    "title": "Imported Assessment",
                    "subject": "Unknown",
                    "status": JobStatus.COMPLETED,
                    "progress": 100.0,
                    "created_at": datetime.utcnow(),
                    "question_paper_path": str(legacy_upload_dir / "question_paper.pdf"),
                    "answer_sheet_path": str(legacy_upload_dir / "answer_sheet.pdf"),
                }
                assessment_store._assessments[assessment_id] = assessment
            else:
                raise HTTPException(status_code=404, detail="Assessment not found")
    
    job = job_manager.get_job_by_assessment(assessment_id)
    
    if not job:
        return AssessmentDetailResponse(
            assessment_id=assessment_id,
            title=assessment.get("title"),
            subject=assessment.get("subject"),
            status=assessment.get("status", JobStatus.COMPLETED),
            progress=assessment.get("progress", 100.0),
            current_stage=None,
            created_at=assessment.get("created_at", datetime.utcnow()),
            started_at=None,
            completed_at=None,
            error_message=None,
        )

    final_result = assessment.get("final_result", {})
    
    return AssessmentDetailResponse(
        assessment_id=job.assessment_id,
        title=job.title or assessment.get("title"),
        subject=job.subject or assessment.get("subject"),
        status=job.status.value,
        progress=job.progress,
        current_stage=job.current_stage.value if job.current_stage else None,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
        questions=final_result.get("structure", {}).get("questions", []),
        answers=final_result.get("answers", []),
        mappings=final_result.get("mappings", []),
        grading_result=final_result.get("grading_result"),
        confidence_summary=final_result.get("confidence_summary"),
        consistency_check=final_result.get("consistency_check"),
        visual_regions=final_result.get("visual_regions", []),
        processing_stages=[
            {
                "stage": s.stage.value,
                "status": s.status,
                "duration_ms": s.duration_ms,
            }
            for s in job.stages
        ],
    )


@router.post("", response_model=AssessmentCreateResponse)
async def create_assessment(
    background_tasks: BackgroundTasks,
    question_paper: UploadFile = File(...),
    answer_sheet: Optional[UploadFile] = File(None),
    title: Optional[str] = None,
    subject: Optional[str] = None,
):
    """Create a new assessment with uploaded files."""
    assessment_id = str(uuid.uuid4())

    question_paper_path = await _save_upload(question_paper, assessment_id, "question_paper")
    answer_sheet_path = None
    if answer_sheet:
        answer_sheet_path = await _save_upload(answer_sheet, assessment_id, "answer_sheet")

    job = job_manager.create_job(
        assessment_id=assessment_id,
        question_paper_path=question_paper_path,
        answer_sheet_path=answer_sheet_path,
        title=title,
        subject=subject,
    )

    assessment_store.create(assessment_id, {
        "id": assessment_id,
        "title": title,
        "subject": subject,
        "job_id": job.job_id,
        "status": "uploaded",
        "question_paper_path": question_paper_path,
        "answer_sheet_path": answer_sheet_path,
    })

    return AssessmentCreateResponse(
        assessment_id=assessment_id,
        title=title,
        subject=subject,
        status="uploaded",
        progress=0.0,
        current_stage=None,
        created_at=job.created_at.isoformat(),
        started_at=None,
        completed_at=None,
        error_message=None,
    )


@router.post(
    "/{assessment_id}/normalize",
    response_model=AssessmentStatusResponse
)
async def normalize_assessment(
    assessment_id: str,
    background_tasks: BackgroundTasks,
):
    """Normalize PDF files for processing."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    job = job_manager.get_job_by_assessment(assessment_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found for assessment")

    if job.status in (JobStatus.COMPLETED, JobStatus.PROCESSING):
        return AssessmentStatusResponse(
            assessment_id=job.assessment_id,
            job_id=job.job_id,
            status=job.status.value,
            progress=job.progress,
            current_stage=job.current_stage.value if job.current_stage else None,
        )

    assessment_store.update(assessment_id, {"status": "normalizing"})
    background_tasks.add_task(job_manager.process_job, job.job_id)

    return AssessmentStatusResponse(
        assessment_id=job.assessment_id,
        job_id=job.job_id,
        status=job.status.value,
        progress=job.progress,
        current_stage=job.current_stage.value if job.current_stage else None,
    )


@router.post(
    "/{assessment_id}/process",
    response_model=AssessmentStatusResponse
)
async def process_assessment(
    assessment_id: str,
    background_tasks: BackgroundTasks,
    request: ProcessAssessmentRequest = ProcessAssessmentRequest(),
):
    """Start full pipeline processing for an assessment."""
    assessment = assessment_store.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    job = job_manager.get_job_by_assessment(assessment_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found for assessment")

    if job.status in (JobStatus.COMPLETED, JobStatus.PROCESSING):
        return AssessmentStatusResponse(
            assessment_id=job.assessment_id,
            job_id=job.job_id,
            status=job.status.value,
            progress=job.progress,
            current_stage=job.current_stage.value if job.current_stage else None,
        )

    assessment_store.update(assessment_id, {"status": "processing"})
    background_tasks.add_task(job_manager.process_job, job.job_id)

    return AssessmentStatusResponse(
        assessment_id=job.assessment_id,
        job_id=job.job_id,
        status=job.status.value,
        progress=job.progress,
        current_stage=job.current_stage.value if job.current_stage else None,
    )


@router.get("", response_model=AssessmentListResponse)
async def list_assessments(
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
):
    """List all assessments with pagination."""
    all_assessments = list(assessment_store._assessments.values())
    
    if status:
        all_assessments = [a for a in all_assessments if a.get("status") == status]
    
    all_assessments.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    total = len(all_assessments)
    start = (page - 1) * page_size
    end = start + page_size
    assessments = all_assessments[start:end]
    
    return AssessmentListResponse(
        assessments=assessments,
        total=total,
        page=page,
        page_size=page_size,
    )


async def _save_upload(file: UploadFile, assessment_id: str, doc_type: str) -> str:
    import shutil
    from pathlib import Path

    upload_dir = Path(settings.UPLOAD_DIR) / assessment_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / f"{doc_type}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return str(file_path)