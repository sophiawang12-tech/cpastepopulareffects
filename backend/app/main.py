from fastapi import Depends, FastAPI, File, UploadFile

from app.clients.vlm_client import VLMClient
from app.models import Template
from app.services.template_parser import TemplateParser

app = FastAPI(title="LoRA Platform")


def get_vlm_client() -> VLMClient:
    # 真实 Claude transport 在 M2/M3 接线；此处占位，测试通过 override 注入 fake。
    def _not_configured(prompt: str, images: list[bytes]) -> str:
        raise RuntimeError("VLM transport not configured yet (wired in M2/M3)")

    return VLMClient(complete_fn=_not_configured)


@app.post("/styles/{style_id}/parse", response_model=Template)
def parse_style(
    style_id: str,
    references: list[UploadFile] = File(...),
    vlm: VLMClient = Depends(get_vlm_client),
) -> Template:
    images = [f.file.read() for f in references]
    parser = TemplateParser(vlm=vlm)
    return parser.parse(style_id=style_id, reference_images=images)
