import uuid
import asyncio
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel

from app.services.job_manager import job_manager, JobStatus, ProcessingJob
from app.services.confidence_engine import confidence_engine, consistency_checker
from app.services.assessment_store import assessment_store
from app.core.config import settings

router = APIRouter(
    prefix="/jobs",
    tags=["Job Processing"],
)


class CreateJobRequest(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None


class JobResponse(BaseModel):
    job_id: str
    assessment_id: str
    status: str
    progress: float
    current_stage: Optional[str] = None
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_message: Optional[str] = None


class JobDetailResponse(JobResponse):
    stages: list = []
    classification_result: Optional[dict] = None
    structure_summary: Optional[dict] = None
    confidence_summary: Optional[dict] = None
    consistency_check: Optional[dict] = None
    final_result: Optional[dict] = None


@router.post("/", response_model=JobResponse)
async def create_job(
    background_tasks: BackgroundTasks,
    question_paper: UploadFile = File(...),
    answer_sheet: Optional[UploadFile] = File(None),
    title: Optional[str] = None,
    subject: Optional[str] = None,
):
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
        "status": "processing",
        "question_paper_path": question_paper_path,
        "answer_sheet_path": answer_sheet_path,
    })

    background_tasks.add_task(job_manager.process_job, job.job_id)

    return JobResponse(
        job_id=job.job_id,
        assessment_id=assessment_id,
        status=job.status.value,
        progress=job.progress,
        current_stage=job.current_stage.value if job.current_stage else None,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        error_message=job.error_message,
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


@router.get("/{job_id}", response_model=JobDetailResponse)
async def get_job(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobDetailResponse(
        job_id=job.job_id,
        assessment_id=job.assessment_id,
        status=job.status.value,
        progress=job.progress,
        current_stage=job.current_stage.value if job.current_stage else None,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        error_message=job.error_message,
        stages=[
            {
                "stage": s.stage.value,
                "status": s.status,
                "duration_ms": s.duration_ms,
                "output": s.output,
                "error": s.error,
            }
            for s in job.stages
        ],
        classification_result={
            "document_type": job.classification_result.document_type.value,
            "extraction_strategy": job.classification_result.extraction_strategy.value,
            "confidence": job.classification_result.confidence,
            "reasoning": job.classification_result.reasoning,
        } if job.classification_result else None,
        structure_summary={
            "total_questions": job.assessment_structure.total_questions,
            "total_marks": job.assessment_structure.total_marks,
            "avg_confidence": job.assessment_structure.avg_confidence,
            "review_required": job.assessment_structure.review_required_count,
        } if job.assessment_structure else None,
        confidence_summary=job.assessment_structure and confidence_engine.calculate_assessment_confidence(job.assessment_structure) or None,
        consistency_check=job.assessment_structure and consistency_checker.check_assessment(job.assessment_structure) or None,
        final_result=assessment_store.get(job.assessment_id).get("final_result") if assessment_store.get(job.assessment_id) else None,
    )


@router.get("/assessment/{assessment_id}", response_model=JobDetailResponse)
async def get_job_by_assessment(assessment_id: str):
    job = job_manager.get_job_by_assessment(assessment_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found for assessment")
    return await get_job(job.job_id)


@router.post("/{job_id}/retry")
async def retry_job(job_id: str, background_tasks: BackgroundTasks):
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status not in (JobStatus.FAILED, JobStatus.REVIEW_REQUIRED):
        raise HTTPException(status_code=400, detail="Job cannot be retried in current state")

    job.status = JobStatus.PENDING
    job.error_message = None
    job.retry_count = 0
    job.stages = []

    background_tasks.add_task(job_manager.process_job, job_id)

    return {"message": "Job retry initiated", "job_id": job_id}


@router.get("/")
async def list_jobs(
    status: Optional[JobStatus] = None,
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
):
    jobs = list(job_manager.jobs.values())
    if status:
        jobs = [j for j in jobs if j.status == status]
    jobs.sort(key=lambda j: j.created_at, reverse=True)
    return {
        "total": len(jobs),
        "jobs": [
            {
                "job_id": j.job_id,
                "assessment_id": j.assessment_id,
                "status": j.status.value,
                "progress": j.progress,
                "created_at": j.created_at.isoformat(),
            }
            for j in jobs[offset:offset+limit]
        ],
    }


@router.get("/stats/overview")
async def get_job_stats():
    jobs = list(job_manager.jobs.values())
    stats = {s.value: 0 for s in JobStatus}
    for job in jobs:
        stats[job.status.value] += 1

    return {
        "total_jobs": len(jobs),
        "by_status": stats,
        "running_jobs": job_manager._running_jobs,
        "max_concurrent": job_manager.max_concurrent,
    }