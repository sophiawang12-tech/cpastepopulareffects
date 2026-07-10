from app.clients.vlm_client import VLMClient
from app.models import Template


class TemplateParser:
    def __init__(self, vlm: VLMClient):
        self._vlm = vlm

    def parse(self, style_id: str, reference_images: list[bytes]) -> Template:
        if not reference_images:
            raise ValueError("reference_images must not be empty")
        data = self._vlm.parse_template(reference_images)
        return Template(
            style_id=style_id,
            version=1,
            prompt_text=data.get("prompt_text", ""),
            params=data.get("params", []),
            preserve=data.get("preserve", []),
        )
