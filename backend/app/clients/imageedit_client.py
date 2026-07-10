from typing import Callable

EditFn = Callable[[bytes, str, dict], bytes]


class ImageEditClient:
    def __init__(self, edit_fn: EditFn):
        self._edit = edit_fn

    def edit(self, image: bytes, prompt: str, params: dict | None = None) -> bytes:
        return self._edit(image, prompt, params or {})
