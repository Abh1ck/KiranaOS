from fastapi import APIRouter

from app.api.v1 import analytics, customers, health, inventory, orders, settings_api, suppliers, voice

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(inventory.router)
api_router.include_router(customers.router)
api_router.include_router(orders.router)
api_router.include_router(suppliers.router)
api_router.include_router(analytics.router)
api_router.include_router(voice.router)
api_router.include_router(settings_api.router)
