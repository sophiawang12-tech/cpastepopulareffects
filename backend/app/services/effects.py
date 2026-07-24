"""效果预设仓储：Recipe（pydantic，接口/领域用） ↔ Effect（SQLModel，持久化）互转与存取。

Effect 表 = 当前指针；EffectVersion 表 = 不可变版本快照（功能6：优化闭环/回滚）。
"""

import uuid

from sqlmodel import Session, select

from app.entities import Effect, EffectVersion
from app.models import Recipe, RecipeParam

_FIELDS = ("name", "type", "description", "key_attributes", "prompt_text",
           "params", "preserve")


def _to_recipe(effect: Effect) -> Recipe:
    return Recipe(
        style_id=effect.style_id,
        version=effect.version,
        name=effect.name,
        type=effect.type,
        description=effect.description,
        key_attributes=effect.key_attributes,
        prompt_text=effect.prompt_text,
        params=[RecipeParam(**p) for p in effect.params],
        preserve=effect.preserve,
    )


class EffectRepository:
    def __init__(self, session: Session):
        self._session = session

    def _snapshot(self, effect: Effect) -> None:
        self._session.add(EffectVersion(
            id=uuid.uuid4().hex,
            effect_id=effect.id,
            version=effect.version,
            name=effect.name, type=effect.type, description=effect.description,
            key_attributes=effect.key_attributes, prompt_text=effect.prompt_text,
            params=effect.params, preserve=effect.preserve,
        ))

    def _max_version(self, effect_id: str) -> int:
        rows = self._session.exec(
            select(EffectVersion).where(EffectVersion.effect_id == effect_id)
        ).all()
        return max((r.version for r in rows), default=0)

    def save(self, recipe: Recipe, effect_id: str) -> Effect:
        effect = Effect(
            id=effect_id,
            style_id=recipe.style_id,
            version=recipe.version,
            name=recipe.name,
            type=recipe.type,
            description=recipe.description,
            key_attributes=recipe.key_attributes,
            prompt_text=recipe.prompt_text,
            params=[p.model_dump() for p in recipe.params],
            preserve=recipe.preserve,
        )
        self._session.add(effect)
        self._snapshot(effect)
        self._session.commit()
        self._session.refresh(effect)
        return effect

    def get(self, effect_id: str) -> Recipe:
        effect = self._session.get(Effect, effect_id)
        if effect is None:
            raise KeyError(effect_id)
        return _to_recipe(effect)

    def update_params(
        self, effect_id: str, params: list[RecipeParam], preserve: list[str]
    ) -> Recipe:
        effect = self._session.get(Effect, effect_id)
        if effect is None:
            raise KeyError(effect_id)
        effect.params = [p.model_dump() for p in params]
        effect.preserve = preserve
        self._session.add(effect)
        self._session.commit()
        self._session.refresh(effect)
        return _to_recipe(effect)

    def adopt(self, effect_id: str, recipe: Recipe) -> Recipe:
        """采纳一份改进效果预设：作为新版本更新当前指针并留存快照。"""
        effect = self._session.get(Effect, effect_id)
        if effect is None:
            raise KeyError(effect_id)
        effect.version = self._max_version(effect_id) + 1
        effect.name = recipe.name
        effect.type = recipe.type
        effect.description = recipe.description
        effect.key_attributes = recipe.key_attributes
        effect.prompt_text = recipe.prompt_text
        effect.params = [p.model_dump() for p in recipe.params]
        effect.preserve = recipe.preserve
        self._session.add(effect)
        self._snapshot(effect)
        self._session.commit()
        self._session.refresh(effect)
        return _to_recipe(effect)

    def versions(self, effect_id: str) -> list[dict]:
        rows = self._session.exec(
            select(EffectVersion).where(EffectVersion.effect_id == effect_id)
        ).all()
        rows.sort(key=lambda r: r.version)
        current = self._session.get(Effect, effect_id)
        cur_v = current.version if current else -1
        return [{
            "version": r.version, "name": r.name, "type": r.type,
            "description": r.description, "prompt_text": r.prompt_text,
            "params": r.params, "preserve": r.preserve,
            "is_current": r.version == cur_v,
        } for r in rows]

    def rollback(self, effect_id: str, version: int) -> Recipe:
        """回滚：把当前指针指向某个历史快照的内容（快照本身不变）。"""
        effect = self._session.get(Effect, effect_id)
        if effect is None:
            raise KeyError(effect_id)
        snap = self._session.exec(
            select(EffectVersion).where(
                EffectVersion.effect_id == effect_id,
                EffectVersion.version == version,
            )
        ).first()
        if snap is None:
            raise KeyError(f"{effect_id}@v{version}")
        effect.version = snap.version
        effect.name = snap.name
        effect.type = snap.type
        effect.description = snap.description
        effect.key_attributes = snap.key_attributes
        effect.prompt_text = snap.prompt_text
        effect.params = snap.params
        effect.preserve = snap.preserve
        self._session.add(effect)
        self._session.commit()
        self._session.refresh(effect)
        return _to_recipe(effect)
