"""配方（Effect）接口：解析存档、查看/改参数、发起复刻。"""

import json
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlmodel import Session

from app.api.deps import (
    get_asset_service,
    get_effect_repository,
    get_reproducer,
    get_storage,
    get_template_parser,
)
from app.db import get_engine, get_session
from app.entities import ApplyJob
from app.models import Recipe, RecipeParam
from app.services.assets import AssetService
from app.services.effects import EffectRepository
from app.services.jobs import ApplyJobRunner
from app.services.reproducer import Reproducer
from app.services.template_parser import TemplateParser
from app.storage import LocalStorage

router = APIRouter(prefix="/effects", tags=["effects"])


class EffectOut(Recipe):
    id: str


class EffectPatch(BaseModel):
    params: list[RecipeParam] | None = None
    preserve: list[str] | None = None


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

    def _run_job() -> None:
        # 后台任务跑在请求响应之后：不复用请求作用域的 session（已被关闭），
        # 为 job 单独开一条新连接，effects/assets 也各自绑定新 session。
        with Session(get_engine()) as job_session:
            runner = ApplyJobRunner(
                session_factory=lambda: Session(get_engine()),
                effects=EffectRepository(job_session),
                assets=AssetService(storage, job_session),
                reproducer=reproducer,
            )
            runner.run(job_id)

    background_tasks.add_task(_run_job)
    return {"job_id": job_id}
