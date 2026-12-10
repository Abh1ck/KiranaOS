import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.v1.router import api_v1_router
from app.api.v1.routers.health import router as health_router
from app.config import settings
from app.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("kiranaos")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("KiranaOS API starting environment=%s", settings.environment)
    yield
    logger.info("KiranaOS API shutting down")


app = FastAPI(
    title="KiranaOS API",
    description="Local-first kirana store operations API. MCP and AI orchestrator land in later phases.",
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

# Documented at GET /health (also available under /api/v1/health).
app.include_router(health_router)
app.include_router(api_v1_router, prefix="/api/v1")
