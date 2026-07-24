"""效果预设（Effect）接口：解析存档、查看/改参数、发起复刻。"""

import json
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlmodel import Session, select

from app.api.deps import (
    get_asset_service,
    get_effect_repository,
    get_optimizer,
    get_reproducer,
    get_storage,
    get_template_parser,
)
from app.db import get_session
from app.entities import ApplyJob, Score
from app.models import Recipe, RecipeParam
from app.services.assets import AssetService
from app.services.effects import EffectRepository
from app.services.jobs import build_and_run
from app.services.optimizer import Optimizer
from app.services.reproducer import Reproducer
from app.services.template_parser import TemplateParser
from app.storage import LocalStorage

router = APIRouter(prefix="/effects", tags=["effects"])


class EffectOut(Recipe):
    id: str


class EffectPatch(BaseModel):
    params: list[RecipeParam] | None = None
    preserve: list[str] | None = None


class ProposedRecipe(BaseModel):
    name: str = ""
    type: str = ""
    description: str = ""
    key_attributes: list[str] = []
    prompt_text: str = ""
    params: list[RecipeParam] = []
    preserve: list[str] = []


class OptimizeIn(BaseModel):
    goal: str = ""


class RollbackIn(BaseModel):
    version: int


def _score_summary(session: Session, effect_id: str) -> str:
    job_ids = session.exec(
        select(ApplyJob.id).where(ApplyJob.effect_id == effect_id)
    ).all()
    if not job_ids:
        return ""
    scores = session.exec(select(Score).where(Score.job_id.in_(job_ids))).all()
    if not scores:
        return ""
    avg = sum(s.total for s in scores) / len(scores)
    comments = [s.comment for s in scores if s.comment][:5]
    tail = ("；点评：" + " / ".join(comments)) if comments else ""
    return f"平均总分 {avg:.0f}/100（共 {len(scores)} 次评分）{tail}"


@router.post("/parse", response_model=EffectOut)
def parse_effect(
    references: list[UploadFile] = File(...),
    parser: TemplateParser = Depends(get_template_parser),
    effects: EffectRepository = Depends(get_effect_repository),
) -> EffectOut:
    images = [f.file.read() for f in references]
    effect_id = uuid.uuid4().hex
    # style_id 目前没有独立的客户端输入面，复用生成的 effect_id 即可。
    recipe = parser.parse(style_id=effect_id, reference_images=images)
    effects.save(recipe, effect_id)
    return EffectOut(id=effect_id, **recipe.model_dump())


@router.get("/{effect_id}", response_model=EffectOut)
def get_effect(
    effect_id: str,
    effects: EffectRepository = Depends(get_effect_repository),
) -> EffectOut:
    try:
        recipe = effects.get(effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")
    return EffectOut(id=effect_id, **recipe.model_dump())


@router.patch("/{effect_id}", response_model=EffectOut)
def patch_effect(
    effect_id: str,
    patch: EffectPatch,
    effects: EffectRepository = Depends(get_effect_repository),
) -> EffectOut:
    try:
        current = effects.get(effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")

    params = patch.params if patch.params is not None else current.params
    preserve = patch.preserve if patch.preserve is not None else current.preserve
    updated = effects.update_params(effect_id, params, preserve)
    return EffectOut(id=effect_id, **updated.model_dump())


@router.post("/{effect_id}/apply", status_code=202)
def apply_effect(
    effect_id: str,
    background_tasks: BackgroundTasks,
    input: UploadFile = File(...),
    overrides: str = Form("{}"),
    preserve: str = Form("[]"),
    session: Session = Depends(get_session),
    assets: AssetService = Depends(get_asset_service),
    effects: EffectRepository = Depends(get_effect_repository),
    reproducer: Reproducer = Depends(get_reproducer),
    storage: LocalStorage = Depends(get_storage),
) -> dict:
    try:
        effects.get(effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")

    try:
        overrides_dict = json.loads(overrides) if overrides else {}
        preserve_list = json.loads(preserve) if preserve else []
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="overrides/preserve must be valid JSON")

    input_bytes = input.file.read()
    input_asset_id = uuid.uuid4().hex
    assets.put(
        input_bytes, kind="input",
        content_type=input.content_type or "image/png",
        asset_id=input_asset_id,
    )

    job_id = uuid.uuid4().hex
    job = ApplyJob(
        id=job_id, effect_id=effect_id, input_asset_id=input_asset_id,
        overrides=overrides_dict, preserve=preserve_list,
    )
    session.add(job)
    session.commit()

    background_tasks.add_task(build_and_run, job_id, storage, reproducer)
    return {"job_id": job_id}


@router.post("/{effect_id}/optimize", response_model=ProposedRecipe)
def optimize_effect(
    effect_id: str,
    body: OptimizeIn,
    session: Session = Depends(get_session),
    effects: EffectRepository = Depends(get_effect_repository),
    optimizer: Optimizer = Depends(get_optimizer),
) -> ProposedRecipe:
    """依据累计评分 + 用户诉求，产出一份改进版效果预设候选（不落库，供人工确认）。"""
    try:
        current = effects.get(effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")

    data = optimizer.propose(current, body.goal, _score_summary(session, effect_id))
    return ProposedRecipe(
        name=data.get("name", ""),
        type=data.get("type", ""),
        description=data.get("description", ""),
        key_attributes=data.get("key_attributes", []),
        prompt_text=data.get("prompt_text", ""),
        params=data.get("params", []),
        preserve=data.get("preserve", []),
    )


@router.post("/{effect_id}/adopt", response_model=EffectOut)
def adopt_effect(
    effect_id: str,
    proposed: ProposedRecipe,
    effects: EffectRepository = Depends(get_effect_repository),
) -> EffectOut:
    """采纳改进效果预设：作为新版本更新当前效果预设并留存快照。"""
    try:
        current = effects.get(effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")

    recipe = Recipe(
        style_id=current.style_id,
        version=current.version,
        **proposed.model_dump(),
    )
    updated = effects.adopt(effect_id, recipe)
    return EffectOut(id=effect_id, **updated.model_dump())


@router.get("/{effect_id}/versions")
def list_versions(
    effect_id: str,
    effects: EffectRepository = Depends(get_effect_repository),
) -> dict:
    try:
        effects.get(effect_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect not found")
    return {"versions": effects.versions(effect_id)}


@router.post("/{effect_id}/rollback", response_model=EffectOut)
def rollback_effect(
    effect_id: str,
    body: RollbackIn,
    effects: EffectRepository = Depends(get_effect_repository),
) -> EffectOut:
    try:
        updated = effects.rollback(effect_id, body.version)
    except KeyError:
        raise HTTPException(status_code=404, detail="effect or version not found")
    return EffectOut(id=effect_id, **updated.model_dump())
