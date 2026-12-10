from fastapi import APIRouter

from app.api.v1.routers import health as health_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router.router)
