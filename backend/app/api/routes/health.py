from fastapi import APIRouter, Depends
from typing import Dict, Any
from app.repositories import get_repository_container
from app.repositories.interfaces import IRepositoryContainer
from app.schemas.common import current_utc_iso
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def get_health(repo: IRepositoryContainer = Depends(get_repository_container)) -> Dict[str, Any]:
    db_health = await repo.check_health()
    llm_fallback = settings.LLM_PROVIDER == "rules" or not settings.LLM_API_KEY
    
    return {
        "status": "healthy" if db_health.get("connected") else "degraded",
        "api": "online",
        "version": "1.0.0",
        "database": db_health,
        "llm": {
            "configured_provider": settings.LLM_PROVIDER,
            "fallback_active": llm_fallback,
            "mode": "deterministic_rules" if llm_fallback else "external_llm",
            "model": settings.LLM_MODEL
        },
        "notifications": {
            "smtp_enabled": settings.is_smtp_configured,
            "notification_email": settings.NOTIFICATION_EMAIL if settings.is_smtp_configured else None
        },
        "timestamp": current_utc_iso()
    }
