"""
Settings API endpoints.
"""
from fastapi import APIRouter, status

from app.schemas.base import ResponseBase
from app.schemas.settings import Provider302SettingsResponse, Provider302SettingsUpdateRequest
from app.services.settings import get_provider_302_settings, update_provider_302_api_key

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get(
    "/provider-302",
    response_model=ResponseBase[Provider302SettingsResponse],
    status_code=status.HTTP_200_OK,
    summary="Get 302 provider settings",
)
async def get_provider_302() -> ResponseBase[Provider302SettingsResponse]:
    return ResponseBase(
        success=True,
        data=Provider302SettingsResponse(**get_provider_302_settings()),
    )


@router.put(
    "/provider-302",
    response_model=ResponseBase[Provider302SettingsResponse],
    status_code=status.HTTP_200_OK,
    summary="Update 302 provider settings",
)
async def update_provider_302(
    payload: Provider302SettingsUpdateRequest,
) -> ResponseBase[Provider302SettingsResponse]:
    return ResponseBase(
        success=True,
        data=Provider302SettingsResponse(**update_provider_302_api_key(payload.api_key)),
    )
