from sqlmodel import Session

from app.db import create_db_and_tables, init_engine
from app.models import Recipe
from app.services.effects import EffectRepository


def _repo(tmp_path) -> EffectRepository:
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    return EffectRepository(Session(eng))


def _recipe(name: str, prompt: str) -> Recipe:
    return Recipe(style_id="s", version=1, name=name, prompt_text=prompt)


def test_save_snapshots_v1(tmp_path):
    repo = _repo(tmp_path)
    repo.save(_recipe("v1", "p1"), "e1")
    vs = repo.versions("e1")
    assert [v["version"] for v in vs] == [1]
    assert vs[0]["is_current"] is True


def test_adopt_bumps_version_and_moves_current(tmp_path):
    repo = _repo(tmp_path)
    repo.save(_recipe("v1", "p1"), "e1")
    repo.adopt("e1", _recipe("v2", "p2"))

    assert repo.get("e1").name == "v2"
    assert repo.get("e1").version == 2
    vs = repo.versions("e1")
    assert [v["version"] for v in vs] == [1, 2]
    assert [v["is_current"] for v in vs] == [False, True]


def test_rollback_repoints_but_keeps_history(tmp_path):
    repo = _repo(tmp_path)
    repo.save(_recipe("v1", "p1"), "e1")
    repo.adopt("e1", _recipe("v2", "p2"))

    r = repo.rollback("e1", 1)
    assert r.name == "v1"
    assert repo.get("e1").version == 1
    # 历史快照仍在，当前指针回到 v1
    vs = repo.versions("e1")
    assert [v["version"] for v in vs] == [1, 2]
    assert [v["is_current"] for v in vs] == [True, False]
