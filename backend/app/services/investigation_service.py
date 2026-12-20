import uuid
import asyncio
from typing import Optional, Tuple
from fastapi import HTTPException, status
from app.repositories.interfaces import IRepositoryContainer
from app.workers.investigation_worker import InvestigationWorker
from app.schemas.investigation_schema import (
    InvestigationRequest,
    InvestigationStartResponse,
    InvestigationStatusResponse,
    InvestigationReport,
)
from app.schemas.common import current_utc_iso
from app.core.config import settings
from app.core.logging import logger


class InvestigationService:
    """
    Manages investigation lifecycle: queueing, reuse, force refresh,
    worker dispatch, and report retrieval.
    """

    def __init__(self, repo: IRepositoryContainer):
        self.repo = repo
        self.worker = InvestigationWorker(repo)
        self._dispatch_lock = asyncio.Lock()

    async def start_investigation(
        self,
        incident_id: str,
        request: InvestigationRequest
    ) -> Tuple[InvestigationStartResponse, int]:
        """
        Starts or reuses an investigation for the specified incident.
        Returns (response, http_status_code)
        """
        # 1. Validate incident existence (404 if missing)
        incident = await self.repo.incidents.get(incident_id)
        if not incident:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Incident '{incident_id}' not found."
            )

        async with self._dispatch_lock:
            # 2. Check for active investigation (queued or running)
            active_inv = await self.repo.investigations.get_active_by_incident(incident_id)
            if active_inv:
                logger.info(f"Reusing active investigation {active_inv.investigation_id} for incident {incident_id}.")
                return InvestigationStartResponse(
                    investigation_id=active_inv.investigation_id,
                    incident_id=incident_id,
                    status=active_inv.status,
                    status_url=f"/api/v1/investigations/{active_inv.investigation_id}",
                    result_url=f"/api/v1/incidents/{incident_id}/investigation",
                    message="Active investigation already in progress; reusing existing job."
                ), status.HTTP_202_ACCEPTED

            # 3. Check for completed investigation if force_refresh is False
            if not request.force_refresh:
                latest = await self.repo.investigations.get_latest_by_incident(incident_id)
                if latest and latest.status == "completed" and latest.report_available:
                    logger.info(f"Reusing existing completed report from investigation {latest.investigation_id}.")
                    return InvestigationStartResponse(
                        investigation_id=latest.investigation_id,
                        incident_id=incident_id,
                        status="completed",
                        status_url=f"/api/v1/investigations/{latest.investigation_id}",
                        result_url=f"/api/v1/incidents/{incident_id}/investigation",
                        message="Reusing existing completed investigation result."
                    ), status.HTTP_200_OK

            # 4. Initiate new investigation
            new_inv_id = f"inv_{uuid.uuid4().hex[:12]}"
            created_at = current_utc_iso()

            queued_record = InvestigationStatusResponse(
                investigation_id=new_inv_id,
                incident_id=incident_id,
                status="queued",
                current_stage="queued",
                progress_percentage=0,
                created_at=created_at,
                updated_at=created_at,
                tool_calls=[],
                errors=[],
                warnings=[],
                report_available=False
            )

            # Persist queued record
            await self.repo.investigations.create(queued_record)

            # Submit to background worker
            options = request.model_dump()
            accepted = await self.worker.submit_investigation(new_inv_id, incident_id, options)
            if not accepted:
                # Update status to failed and return 503
                queued_record.status = "failed"
                queued_record.errors = ["Worker execution queue rejected submission."]
                await self.repo.investigations.update(queued_record)
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Worker rejected investigation submission."
                )

            final_status = "queued"
            response_code = status.HTTP_202_ACCEPTED
            message = "Investigation accepted."
            if settings.is_serverless_inline:
                latest_rec = await self.repo.investigations.get(new_inv_id)
                if latest_rec:
                    final_status = latest_rec.status
                if final_status == "completed":
                    response_code = status.HTTP_200_OK
                    message = "Investigation completed."
                elif final_status == "failed":
                    message = "Investigation finished with errors."

            logger.info(f"Investigation {new_inv_id} accepted for incident {incident_id} (status={final_status}).")
            return InvestigationStartResponse(
                investigation_id=new_inv_id,
                incident_id=incident_id,
                status=final_status,
                status_url=f"/api/v1/investigations/{new_inv_id}",
                result_url=f"/api/v1/incidents/{incident_id}/investigation",
                message=message
            ), response_code

    async def get_investigation_status(self, investigation_id: str) -> InvestigationStatusResponse:
        inv = await self.repo.investigations.get(investigation_id)
        if not inv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Investigation '{investigation_id}' not found."
            )
        return inv

    async def get_incident_report(self, incident_id: str):
        # 1. Validate incident exists
        incident = await self.repo.incidents.get(incident_id)
        if not incident:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Incident '{incident_id}' not found."
            )

        # 2. Find latest investigation
        latest = await self.repo.investigations.get_latest_by_incident(incident_id)
        if not latest:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No investigation exists for incident '{incident_id}'."
            )

        if latest.status in ["queued", "running"]:
            raise HTTPException(
                status_code=status.HTTP_202_ACCEPTED,
                detail={
                    "message": "Investigation is currently processing.",
                    "investigation_id": latest.investigation_id,
                    "status": latest.status,
                    "current_stage": latest.current_stage,
                    "progress_percentage": latest.progress_percentage
                }
            )

        if latest.status == "failed":
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "message": "Investigation failed.",
                    "investigation_id": latest.investigation_id,
                    "errors": latest.errors
                }
            )

        if latest.report:
            return latest.report

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report not found for investigation '{latest.investigation_id}'."
        )
