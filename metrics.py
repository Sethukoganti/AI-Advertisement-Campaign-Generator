import time
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

APP_START_TIME = time.monotonic()

HTTP_REQUESTS_TOTAL = Counter(
    "atelier_http_requests_total",
    "Total HTTP requests processed by Atelier API",
    ["method", "route", "status_code"],
)

HTTP_REQUEST_DURATION = Histogram(
    "atelier_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "route"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 15.0),
)

HTTP_ACTIVE_REQUESTS = Gauge(
    "atelier_http_active_requests",
    "Number of in-flight HTTP requests",
)

AI_REQUESTS_TOTAL = Counter(
    "atelier_ai_requests_total",
    "Total AI text generation requests",
    ["provider", "operation", "status"],
)

AI_REQUEST_DURATION = Histogram(
    "atelier_ai_request_duration_seconds",
    "AI text generation latency in seconds",
    ["provider", "operation"],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 45.0),
)

AI_ERRORS_TOTAL = Counter(
    "atelier_ai_errors_total",
    "Total AI provider errors",
    ["provider", "error_category"],
)

AI_TOKENS_TOTAL = Counter(
    "atelier_ai_tokens_total",
    "Estimated or reported AI tokens",
    ["provider", "token_type"],
)

IMAGE_GENERATION_TOTAL = Counter(
    "atelier_image_generation_total",
    "Total promotional image generation requests",
    ["provider", "status"],
)

IMAGE_GENERATION_DURATION = Histogram(
    "atelier_image_generation_duration_seconds",
    "Image generation latency in seconds",
    ["provider"],
)

VOICEOVER_GENERATION_TOTAL = Counter(
    "atelier_voiceover_generation_total",
    "Total voiceover generation requests",
    ["provider", "status"],
)

VOICEOVER_GENERATION_DURATION = Histogram(
    "atelier_voiceover_generation_duration_seconds",
    "Voiceover generation latency in seconds",
    ["provider"],
)

BACKGROUND_REMOVAL_TOTAL = Counter(
    "atelier_background_removal_total",
    "Total background removal requests",
    ["model", "status"],
)

BACKGROUND_REMOVAL_DURATION = Histogram(
    "atelier_background_removal_duration_seconds",
    "Background removal latency in seconds",
    ["model"],
)

ACTIVE_JOBS = Gauge(
    "atelier_active_jobs",
    "Number of currently active background generation jobs",
)

UPTIME_SECONDS = Gauge(
    "atelier_uptime_seconds",
    "Application uptime in seconds",
)


def render_prometheus_metrics() -> tuple[bytes, str]:
    UPTIME_SECONDS.set(round(time.monotonic() - APP_START_TIME, 2))
    return generate_latest(), CONTENT_TYPE_LATEST

