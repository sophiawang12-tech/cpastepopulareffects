"""复刻 job 接口：前端轮询进度用。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db import get_session
from app.entities import ApplyJob

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}")
def get_job(job_id: str, session: Session = Depends(get_session)) -> dict:
    job = session.get(ApplyJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return {
        "status": job.status,
        "progress": job.progress,
        "stage": job.stage,
        "result_asset_id": job.result_asset_id,
        "error": job.error,
    }
