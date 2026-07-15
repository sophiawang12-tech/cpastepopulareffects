"""复刻 job 接口：进度轮询 + 结果评分 + 对话式二次编辑（版本链）。"""

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException
from sqlmodel import Session

from app.api.deps import (
    get_asset_service,
    get_effect_repository,
    get_reproducer,
    get_scorer,
    get_storage,
)
from app.db import get_session
from app.entities import ApplyJob, Score
from app.services.assets import AssetService
from app.services.effects import EffectRepository
from app.services.jobs import build_and_run
from app.services.reproducer import Reproducer
from app.services.scorer import Scorer
from app.storage import LocalStorage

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


@router.post("/{job_id}/edit", status_code=202)
def edit_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    instruction: str = Form(...),
    session: Session = Depends(get_session),
    reproducer: Reproducer = Depends(get_reproducer),
    storage: LocalStorage = Depends(get_storage),
) -> dict:
    """对话式二次编辑：以该 job 的结果图为输入，按自然语言指令再编辑，产出新版本。"""
    parent = session.get(ApplyJob, job_id)
    if parent is None:
        raise HTTPException(status_code=404, detail="job not found")
    if parent.status != "done" or not parent.result_asset_id:
        raise HTTPException(status_code=409, detail="parent job has no result to edit")
    if not instruction.strip():
        raise HTTPException(status_code=422, detail="instruction must not be empty")

    new_id = uuid.uuid4().hex
    child = ApplyJob(
        id=new_id,
        effect_id=parent.effect_id,
        input_asset_id=parent.result_asset_id,  # 在上一版结果上继续编辑
        instruction=instruction,
        parent_job_id=job_id,
    )
    session.add(child)
    session.commit()

    background_tasks.add_task(build_and_run, new_id, storage, reproducer)
    return {"job_id": new_id}


@router.get("/{job_id}/lineage")
def get_lineage(job_id: str, session: Session = Depends(get_session)) -> dict:
    """返回从根到该 job 的版本链（含每版结果与指令），供前端做版本时间线。"""
    if session.get(ApplyJob, job_id) is None:
        raise HTTPException(status_code=404, detail="job not found")

    chain: list[dict] = []
    cur: str | None = job_id
    seen: set[str] = set()
    while cur and cur not in seen:
        seen.add(cur)
        job = session.get(ApplyJob, cur)
        if job is None:
            break
        chain.append({
            "job_id": job.id,
            "instruction": job.instruction,
            "status": job.status,
            "result_asset_id": job.result_asset_id,
            "parent_job_id": job.parent_job_id,
        })
        cur = job.parent_job_id
    chain.reverse()  # 根在前
    return {"versions": chain}
