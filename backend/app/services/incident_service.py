from typing import List, Tuple, Optional, Dict, Any
import uuid
from fastapi import HTTPException, status
from app.repositories.interfaces import IRepositoryContainer
from app.schemas.incident_schema import Incident, IncidentCreate, IncidentFilter
from app.schemas.alert_schema import Alert, AlertCreate
from app.schemas.common import current_utc_iso
from app.data.synthetic_seeds import get_synthetic_dataset
from app.core.logging import logger


class IncidentService:
    def __init__(self, repo: IRepositoryContainer):
        self.repo = repo

    async def seed_data_if_empty(self):
        incidents, total = await self.repo.incidents.list(IncidentFilter(is_historical=None, page=1, page_size=5))
        if total == 0:
            logger.info("Initializing repository with deterministic synthetic incident and alert dataset...")
            synthetic_incidents, synthetic_alerts = get_synthetic_dataset()
            for inc in synthetic_incidents:
                await self.repo.incidents.create(inc)
            for alt in synthetic_alerts:
                await self.repo.alerts.create(alt)
            logger.info(f"Seeded {len(synthetic_incidents)} incidents and {len(synthetic_alerts)} alerts successfully.")
        from app.services.dataset_service import DatasetService
        await DatasetService(self.repo).ensure_default_dataset()

    async def create_incident(self, incident_in: IncidentCreate) -> Incident:
        inc_id = incident_in.id or f"inc-{uuid.uuid4().hex[:8]}"
        now = current_utc_iso()
        inc = Incident(
            id=inc_id,
            created_at=now,
            updated_at=now,
            **incident_in.model_dump(exclude={"id"}),
        )
        return await self.repo.incidents.create(inc)

    async def get_incident(self, incident_id: str) -> Incident:
        inc = await self.repo.incidents.get(incident_id)
        if not inc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Incident '{incident_id}' not found."
            )
        return inc

    async def list_incidents(self, filter_params: IncidentFilter) -> Dict[str, Any]:
        items, total = await self.repo.incidents.list(filter_params)
        return {
            "items": items,
            "total": total,
            "page": filter_params.page,
            "page_size": filter_params.page_size,
            "total_pages": max(1, (total + filter_params.page_size - 1) // filter_params.page_size)
        }

    async def create_alert(self, alert_in: AlertCreate) -> Alert:
        import uuid
        from app.schemas.common import current_utc_iso
        aid = alert_in.id or f"alt-{uuid.uuid4().hex[:8]}"
        ts = alert_in.timestamp or current_utc_iso()
        alert = Alert(
            id=aid,
            timestamp=ts,
            **alert_in.model_dump(exclude={"id", "timestamp"})
        )
        return await self.repo.alerts.create(alert)

    async def list_alerts(self, limit: int = 100, host: Optional[str] = None, severity: Optional[str] = None) -> List[Alert]:
        return await self.repo.alerts.list(limit=limit, host=host, severity=severity)
