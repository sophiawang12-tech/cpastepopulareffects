from pathlib import Path

from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.api import assets as assets_api
from app.api import effects as effects_api
from app.api import jobs as jobs_api
from app.api.deps import get_settings, get_template_parser
from app.db import create_db_and_tables, init_engine
from app.models import Recipe
from app.services.template_parser import TemplateParser

app = FastAPI(title="LoRA Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://localhost:\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    settings = get_settings()
    Path("data").mkdir(parents=True, exist_ok=True)
    init_engine(settings.database_url)
    create_db_and_tables()


app.include_router(effects_api.router)
app.include_router(jobs_api.router)
app.include_router(assets_api.router)


@app.post("/styles/{style_id}/parse", response_model=Recipe)
def parse_style(
    style_id: str,
    references: list[UploadFile] = File(...),
    parser: TemplateParser = Depends(get_template_parser),
) -> Recipe:
    images = [f.file.read() for f in references]
    return parser.parse(style_id=style_id, reference_images=images)
