"""资产服务：把图片字节写入磁盘（LocalStorage）并在 DB 里登记 Asset 行，供后续按 id 读取。"""

from sqlmodel import Session

from app.entities import Asset
from app.storage import LocalStorage


class AssetService:
    def __init__(self, storage: LocalStorage, session: Session):
        self._storage = storage
        self._session = session

    def put(
        self, data: bytes, kind: str, content_type: str, asset_id: str
    ) -> Asset:
        key = f"{kind}/{asset_id}"
        self._storage.put(key, data)
        asset = Asset(id=asset_id, path=key, kind=kind, content_type=content_type)
        self._session.add(asset)
        self._session.commit()
        self._session.refresh(asset)
        return asset

    def get(self, asset_id: str) -> Asset:
        asset = self._session.get(Asset, asset_id)
        if asset is None:
            raise KeyError(asset_id)
        return asset

    def get_bytes(self, asset_id: str) -> bytes:
        asset = self.get(asset_id)
        return self._storage.get(asset.path)
