from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from app.repositories import get_repository_container
from app.repositories.interfaces import IRepositoryContainer
from app.services.incident_service import IncidentService
from app.schemas.alert_schema import Alert, AlertCreate

router = APIRouter()


@router.get("/alerts", response_model=List[Alert])
async def list_alerts(
    host: Optional[str] = Query(None, description="Filter alerts by host"),
    severity: Optional[str] = Query(None, description="Filter alerts by severity"),
    limit: int = Query(100, ge=1, le=500, description="Max alerts to return"),
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    service = IncidentService(repo)
    return await service.list_alerts(limit=limit, host=host, severity=severity)


@router.post("/alerts", response_model=Alert, status_code=status.HTTP_201_CREATED)
async def create_alert(
    alert_in: AlertCreate,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    service = IncidentService(repo)
    return await service.create_alert(alert_in)
