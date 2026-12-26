from fastapi import APIRouter

from app.api.v1 import (
    assets,
    assistant,
    auth,
    brand,
    campaigns,
    competitors,
    experiments,
    export,
    generate,
    providers,
)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(brand.router)
api_v1_router.include_router(campaigns.router)
api_v1_router.include_router(assets.router)
api_v1_router.include_router(generate.router)
api_v1_router.include_router(export.router)
api_v1_router.include_router(providers.router)
api_v1_router.include_router(competitors.router)
api_v1_router.include_router(experiments.router)
api_v1_router.include_router(assistant.router)
