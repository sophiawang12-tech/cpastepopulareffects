"""复刻 job 接口：进度轮询 + 结果评分。"""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.api.deps import get_asset_service, get_effect_repository, get_scorer
from app.db import get_session
from app.entities import ApplyJob, Score
from app.services.assets import AssetService
from app.services.effects import EffectRepository
from app.services.scorer import Scorer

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


@router.post("/{job_id}/score")
def score_job(
    job_id: str,
    session: Session = Depends(get_session),
    scorer: Scorer = Depends(get_scorer),
    assets: AssetService = Depends(get_asset_service),
    effects: EffectRepository = Depends(get_effect_repository),
) -> dict:
    job = session.get(ApplyJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    if job.status != "done" or not job.result_asset_id:
        raise HTTPException(status_code=409, detail="job has no result to score")

    try:
        recipe = effects.get(job.effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")

    input_bytes = assets.get_bytes(job.input_asset_id)
    output_bytes = assets.get_bytes(job.result_asset_id)
    result = scorer.score(recipe, input_bytes, output_bytes)

    score = Score(
        id=uuid.uuid4().hex,
        job_id=job_id,
        total=result["total"],
        dimensions=result["dimensions"],
        comment=result["comment"],
    )
    session.add(score)
    session.commit()

    return {"total": score.total, "dimensions": score.dimensions, "comment": score.comment}
