from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import close_db, connect_db
from app.core.errors import register_exception_handlers
from app.providers.factory import get_embedding_provider
from app.rag.seed_loader import ensure_seed_knowledge
from app.workers.pipeline_runner import get_faiss_store


@asynccontextmanager
async def lifespan(_: FastAPI):
    db = await connect_db()
    await ensure_seed_knowledge(db, get_faiss_store(), get_embedding_provider())
    yield
    await close_db()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.app_name} API",
        version="1.0.0",
        docs_url="/api/v1/docs",
        openapi_url="/api/v1/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_exception_handlers(app)
    app.include_router(api_v1_router)

    @app.get("/api/v1/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok", "app": settings.app_name}

    return app


app = create_app()
