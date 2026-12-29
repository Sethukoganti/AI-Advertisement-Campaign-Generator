import hmac
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import close_db, connect_db
from app.core.errors import register_exception_handlers
from app.core.metrics import (
    HTTP_ACTIVE_REQUESTS,
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS_TOTAL,
    render_prometheus_metrics,
)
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

    @app.middleware("http")
    async def prometheus_http_middleware(request: Request, call_next):
        if request.url.path == "/metrics":
            return await call_next(request)
        route_obj = request.scope.get("route")
        route_label = getattr(route_obj, "path", request.url.path)
        HTTP_ACTIVE_REQUESTS.inc()
        start = time.perf_counter()
        status_code = "500"
        try:
            response = await call_next(request)
            status_code = str(response.status_code)
            return response
        finally:
            elapsed = time.perf_counter() - start
            HTTP_ACTIVE_REQUESTS.dec()
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method,
                route=route_label,
                status_code=status_code,
            ).inc()
            HTTP_REQUEST_DURATION.labels(
                method=request.method,
                route=route_label,
            ).observe(elapsed)

    register_exception_handlers(app)
    app.include_router(api_v1_router)

    @app.get("/api/v1/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok", "app": settings.app_name}

    @app.get("/metrics", include_in_schema=False)
async def metrics_endpoint(request: Request) -> Response:
    if not settings.prometheus_enabled:
        return Response(status_code=404)

    expected_token = settings.prometheus_bearer_token

    # Fail closed if the monitoring token is not configured.
    if not expected_token:
        return Response(
            content="Metrics authentication is not configured",
            status_code=503,
        )

    authorization = request.headers.get("Authorization", "")
    scheme, separator, provided_token = authorization.partition(" ")

    if (
        scheme.lower() != "bearer"
        or not separator
        or not hmac.compare_digest(provided_token, expected_token)
    ):
        return Response(
            content="Unauthorized",
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload, content_type = render_prometheus_metrics()

    return Response(
        content=payload,
        media_type=content_type,
    )

    return app


app = create_app()
