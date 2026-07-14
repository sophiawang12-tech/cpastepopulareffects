from sqlmodel import Session

from app.db import init_engine, create_db_and_tables
from app.entities import Effect, ApplyJob, Asset


def test_effect_roundtrip_with_json_fields(tmp_path):
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    with Session(eng) as s:
        e = Effect(id="e1", name="px", type="slit", description="d",
                   key_attributes=["a", "b"], prompt_text="stretch {dir}",
                   params=[{"name": "dir", "type": "enum", "default": "h",
                            "description": "方向", "options": ["h", "v"]}],
                   preserve=["主体"])
        s.add(e)
        s.commit()
    with Session(eng) as s:
        got = s.get(Effect, "e1")
        assert got.key_attributes == ["a", "b"] and got.params[0]["name"] == "dir"


def test_applyjob_defaults(tmp_path):
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    with Session(eng) as s:
        j = ApplyJob(id="j1", effect_id="e1", input_asset_id="a1", overrides={})
        s.add(j)
        s.commit()
        s.refresh(j)
        assert j.status == "queued" and j.progress == 0 and j.stage == "queued"


def test_asset_roundtrip(tmp_path):
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    with Session(eng) as s:
        a = Asset(id="a1", path="input/a1.png", kind="input")
        s.add(a)
        s.commit()
    with Session(eng) as s:
        got = s.get(Asset, "a1")
        assert got.path == "input/a1.png" and got.kind == "input"
        assert got.content_type == "image/png"
