import pytest
from sqlmodel import Session

from app.db import init_engine, create_db_and_tables
from app.entities import ApplyJob
from app.models import Recipe, RecipeParam
from app.services.assets import AssetService
from app.services.effects import EffectRepository
from app.services.jobs import ApplyJobRunner
from app.storage import LocalStorage


class _FakeReproducer:
    def __init__(self, result: bytes = b"result", raise_error: Exception | None = None):
        self._result = result
        self._raise_error = raise_error

    def reproduce(self, recipe, image, overrides=None, preserve=None, instruction=None):
        if self._raise_error is not None:
            raise self._raise_error
        return self._result


@pytest.fixture
def setup(tmp_path):
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    storage = LocalStorage(tmp_path / "storage")

    session = Session(eng)
    effects = EffectRepository(session)
    assets = AssetService(storage, session)

    recipe = Recipe(
        style_id="s", version=1, prompt_text="do {a}",
        params=[RecipeParam(name="a", type="str", default="x", description="")],
    )
    effects.save(recipe, "e1")
    assets.put(b"input-bytes", kind="input", content_type="image/png", asset_id="a1")

    with Session(eng) as s:
        job = ApplyJob(id="j1", effect_id="e1", input_asset_id="a1", overrides={})
        s.add(job)
        s.commit()

    return eng, effects, assets


def test_run_completes_job_and_stores_result(setup):
    eng, effects, assets = setup
    runner = ApplyJobRunner(
        session_factory=lambda: Session(eng),
        effects=effects,
        assets=assets,
        reproducer=_FakeReproducer(result=b"result"),
    )
    runner.run("j1")

    with Session(eng) as s:
        job = s.get(ApplyJob, "j1")
        assert job.status == "done"
        assert job.progress == 100
        assert job.stage == "done"
        result_asset_id = job.result_asset_id
        assert result_asset_id is not None

    assert assets.get_bytes(result_asset_id) == b"result"


def test_run_marks_job_error_on_reproducer_exception(setup):
    eng, effects, assets = setup
    runner = ApplyJobRunner(
        session_factory=lambda: Session(eng),
        effects=effects,
        assets=assets,
        reproducer=_FakeReproducer(raise_error=RuntimeError("boom")),
    )
    runner.run("j1")

    with Session(eng) as s:
        job = s.get(ApplyJob, "j1")
        assert job.status == "error"
        assert job.error is not None and "boom" in job.error
        assert job.result_asset_id is None


def test_run_missing_job_raises_key_error(setup):
    eng, effects, assets = setup
    runner = ApplyJobRunner(
        session_factory=lambda: Session(eng),
        effects=effects,
        assets=assets,
        reproducer=_FakeReproducer(),
    )
    with pytest.raises(KeyError):
        runner.run("missing")
