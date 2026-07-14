import pytest
from sqlmodel import Session

from app.db import init_engine, create_db_and_tables
from app.models import Recipe, RecipeParam
from app.services.effects import EffectRepository


@pytest.fixture
def repo(tmp_path):
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    session = Session(eng)
    yield EffectRepository(session)
    session.close()


def _recipe():
    return Recipe(
        style_id="px", version=1, name="像素拉伸", type="slit-scan",
        description="把主体拖尾拉成水平色带", key_attributes=["水平拉伸", "保主体"],
        prompt_text="stretch {dir}",
        params=[RecipeParam(name="dir", type="enum", default="h",
                             options=["h", "v"], description="方向")],
        preserve=["主体结构"],
    )


def test_save_then_get_roundtrips_recipe(repo):
    repo.save(_recipe(), "e1")
    got = repo.get("e1")
    assert got.name == "像素拉伸"
    assert got.type == "slit-scan"
    assert got.key_attributes == ["水平拉伸", "保主体"]
    assert got.params[0].name == "dir"
    assert got.params[0].options == ["h", "v"]
    assert got.preserve == ["主体结构"]


def test_get_missing_id_raises_key_error(repo):
    with pytest.raises(KeyError):
        repo.get("missing")


def test_update_params_persists_new_values(repo):
    repo.save(_recipe(), "e1")
    new_params = [RecipeParam(name="dir", type="enum", default="v",
                               options=["h", "v"], description="方向")]
    updated = repo.update_params("e1", new_params, ["主体结构", "颜色"])
    assert updated.params[0].default == "v"
    assert updated.preserve == ["主体结构", "颜色"]

    got = repo.get("e1")
    assert got.params[0].default == "v"
    assert got.preserve == ["主体结构", "颜色"]
