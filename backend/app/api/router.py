from fastapi import APIRouter
from app.api.routes import health, incidents, alerts, investigations, datasets, chat

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(incidents.router, tags=["Incidents"])
api_router.include_router(alerts.router, tags=["Alerts"])
api_router.include_router(investigations.router, tags=["Investigations"])
api_router.include_router(datasets.router, tags=["Datasets"])
api_router.include_router(chat.router, tags=["Chatbot"])
