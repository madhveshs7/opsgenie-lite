from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, Response, status
from app.repositories import get_repository_container
from app.repositories.interfaces import IRepositoryContainer
from app.services.incident_service import IncidentService
from app.services.investigation_service import InvestigationService
from app.schemas.incident_schema import Incident, IncidentCreate, IncidentFilter
from app.schemas.investigation_schema import (
    InvestigationRequest,
    InvestigationStartResponse,
    InvestigationReport,
)

router = APIRouter()


@router.get("/incidents", response_model=Dict[str, Any])
async def list_incidents(
    severity: Optional[str] = Query(None, description="Filter by severity: Critical, High, Medium, Low"),
    status: Optional[str] = Query(None, description="Filter by status: Open, Investigating, Mitigated, Resolved, Closed"),
    service: Optional[str] = Query(None, description="Filter by service name"),
    host: Optional[str] = Query(None, description="Filter by host"),
    category: Optional[str] = Query(None, description="Filter by category: Compute, Memory, Storage, Network, etc."),
    data_center: Optional[str] = Query(None, description="Filter by data center facility"),
    search: Optional[str] = Query(None, description="Search keyword in title or description"),
    is_historical: Optional[bool] = Query(False, description="Filter historical records vs live incidents"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    service_layer = IncidentService(repo)
    filter_params = IncidentFilter(
        severity=severity,
        status=status,
        service=service,
        host=host,
        category=category,
        data_center=data_center,
        search=search,
        is_historical=is_historical,
        page=page,
        page_size=page_size
    )
    return await service_layer.list_incidents(filter_params)


@router.post("/incidents", response_model=Incident, status_code=status.HTTP_201_CREATED)
async def create_incident(
    incident_in: IncidentCreate,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    service_layer = IncidentService(repo)
    return await service_layer.create_incident(incident_in)


@router.get("/incidents/{incident_id}", response_model=Incident)
async def get_incident(
    incident_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    service_layer = IncidentService(repo)
    return await service_layer.get_incident(incident_id)


@router.post(
    "/incidents/{incident_id}/investigate",
    response_model=InvestigationStartResponse,
    status_code=status.HTTP_202_ACCEPTED
)
async def investigate_incident(
    incident_id: str,
    response: Response,
    request: Optional[InvestigationRequest] = None,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    inv_request = request or InvestigationRequest()
    inv_service = InvestigationService(repo)
    start_resp, code = await inv_service.start_investigation(incident_id, inv_request)
    response.status_code = code
    return start_resp


@router.get("/incidents/{incident_id}/investigation")
async def get_incident_investigation(
    incident_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    inv_service = InvestigationService(repo)
    return await inv_service.get_incident_report(incident_id)
