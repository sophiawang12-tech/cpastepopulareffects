"""资产接口：按 id 取回上传图/复刻结果图的字节。"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.api.deps import get_asset_service
from app.services.assets import AssetService

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("/{asset_id}")
def get_asset(
    asset_id: str,
    assets: AssetService = Depends(get_asset_service),
) -> Response:
    try:
        asset = assets.get(asset_id)
        data = assets.get_bytes(asset_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="asset not found")
    return Response(content=data, media_type=asset.content_type)
