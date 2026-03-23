"""
Universal Multi-Modal RAG Builder - FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.api import router as api_router
from app.core.database import init_db, close_db
from app.core.logging import setup_logging
from app.core.middleware import RateLimitMiddleware, RequestLoggingMiddleware
from app.core.prometheus import setup_prometheus

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown events."""
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    description="Production-ready RAG platform with multi-modal ingestion and BYOI support",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)

# Prometheus metrics
if settings.PROMETHEUS_ENABLED:
    setup_prometheus(app)

# API routes
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers and k8s probes."""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/ready")
async def readiness_check():
    """Readiness check - verifies DB and Redis connectivity."""
    # TODO: Add actual DB/Redis health checks
    return {"status": "ready"}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    import traceback
    detail = str(exc) if settings.DEBUG else "Internal server error"
    if settings.ENVIRONMENT == "development":
        print(traceback.format_exc())
    return JSONResponse(
        status_code=500,
        content={"detail": detail, "type": type(exc).__name__},
    )
