"""配方仓储：Recipe（pydantic，接口/领域用） ↔ Effect（SQLModel，持久化）互转与存取。"""

from sqlmodel import Session

from app.entities import Effect
from app.models import Recipe, RecipeParam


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
