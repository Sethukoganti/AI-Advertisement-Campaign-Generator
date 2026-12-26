from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_current_user, rate_limit
from app.core.errors import AppError
from app.providers.factory import (
    get_text_provider_status,
    set_runtime_text_provider,
    test_text_provider,
)

router = APIRouter(
    prefix="/providers",
    tags=["providers"],
    dependencies=[Depends(rate_limit)],
)


class ProviderTestRequest(BaseModel):
    provider: Optional[Literal["gemini", "groq", "mock"]] = None


class ProviderSelectRequest(BaseModel):
    provider: Literal["gemini", "groq", "mock"]
    fallback_provider: Optional[Literal["gemini", "groq", "none"]] = None


@router.get("/status")
async def provider_status(
    _: dict = Depends(get_current_user),
) -> dict:
    return get_text_provider_status()


@router.post("/test")
async def provider_test(
    payload: Optional[ProviderTestRequest] = None,
    _: dict = Depends(get_current_user),
) -> dict:
    target = payload.provider if payload else None
    return await test_text_provider(target)


@router.post("/select")
async def provider_select(
    payload: ProviderSelectRequest,
    _: dict = Depends(get_current_user),
) -> dict:
    status = get_text_provider_status()
    providers = status["providers"]
    if payload.provider != "mock" and not providers[payload.provider]["available"]:
        raise AppError(
            "PROVIDER_UNAVAILABLE",
            f"Cannot switch to '{payload.provider}' because its API key is not configured on the backend.",
            status_code=400,
        )
    if (
        payload.fallback_provider
        and payload.fallback_provider != "none"
        and not providers[payload.fallback_provider]["available"]
    ):
        raise AppError(
            "FALLBACK_UNAVAILABLE",
            f"Cannot set fallback to '{payload.fallback_provider}' because its API key is not configured.",
            status_code=400,
        )
    set_runtime_text_provider(payload.provider, payload.fallback_provider)
    return get_text_provider_status()

