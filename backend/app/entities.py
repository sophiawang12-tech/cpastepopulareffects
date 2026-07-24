from sqlalchemy import Column, JSON
from sqlmodel import SQLModel, Field


class Effect(SQLModel, table=True):
    id: str = Field(primary_key=True)
    style_id: str = ""
    version: int = 1
    name: str = ""
    type: str = ""
    description: str = ""
    key_attributes: list = Field(default_factory=list, sa_column=Column(JSON))
    prompt_text: str = ""
    params: list = Field(default_factory=list, sa_column=Column(JSON))
    preserve: list = Field(default_factory=list, sa_column=Column(JSON))


class Asset(SQLModel, table=True):
    id: str = Field(primary_key=True)
    path: str
    kind: str  # reference | input | result
    content_type: str = "image/png"


class ApplyJob(SQLModel, table=True):
    id: str = Field(primary_key=True)
    effect_id: str
    input_asset_id: str
    overrides: dict = Field(default_factory=dict, sa_column=Column(JSON))
    preserve: list = Field(default_factory=list, sa_column=Column(JSON))
    status: str = "queued"       # queued | running | done | error
    progress: int = 0            # 0-100
    stage: str = "queued"
    result_asset_id: str | None = None
    error: str | None = None
    # 功能5：二次编辑版本链
    parent_job_id: str | None = None
    instruction: str | None = None


class Score(SQLModel, table=True):
    id: str = Field(primary_key=True)
    job_id: str
    total: int = 0  # 0-100
    dimensions: list = Field(default_factory=list, sa_column=Column(JSON))
    comment: str = ""


class EffectVersion(SQLModel, table=True):
    """效果预设版本的不可变快照。Effect 表是「当前指针」，此表是历史。"""

    id: str = Field(primary_key=True)
    effect_id: str
    version: int
    name: str = ""
    type: str = ""
    description: str = ""
    key_attributes: list = Field(default_factory=list, sa_column=Column(JSON))
    prompt_text: str = ""
    params: list = Field(default_factory=list, sa_column=Column(JSON))
    preserve: list = Field(default_factory=list, sa_column=Column(JSON))
