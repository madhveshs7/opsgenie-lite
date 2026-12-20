import asyncio
import traceback
from typing import Dict, Any, Optional
from app.repositories.interfaces import IRepositoryContainer
from app.agents.graph import build_investigation_graph
from app.schemas.investigation_schema import InvestigationStatusResponse
from app.schemas.common import current_utc_iso
from app.core.config import settings
from app.core.logging import logger


class InvestigationWorker:
    """
    Asynchronous background investigation worker.
    Executes compiled LangGraph workflows, manages stage transitions,
    and guarantees per-incident concurrency locking.
    """

    def __init__(self, repo: IRepositoryContainer):
        self.repo = repo
        self._incident_locks: Dict[str, asyncio.Lock] = {}
        self._global_lock = asyncio.Lock()
        self._should_fail_submission = False  # For test simulation

    def set_submission_failure_simulation(self, should_fail: bool):
        self._should_fail_submission = should_fail

    async def _get_incident_lock(self, incident_id: str) -> asyncio.Lock:
        async with self._global_lock:
            if incident_id not in self._incident_locks:
                self._incident_locks[incident_id] = asyncio.Lock()
            return self._incident_locks[incident_id]

    async def submit_investigation(
        self,
        investigation_id: str,
        incident_id: str,
        options: Dict[str, Any]
    ) -> bool:
        """
        Submits job to background runner. Returns True only if successfully accepted.
        """
        if self._should_fail_submission:
            logger.error(f"Worker submission rejected for investigation {investigation_id} (simulated failure).")
            return False

        if settings.is_serverless_inline:
            await self._run_investigation(investigation_id, incident_id, options)
        else:
            # Launch background task
            asyncio.create_task(self._run_investigation(investigation_id, incident_id, options))
        return True

    async def _run_investigation(
        self,
        investigation_id: str,
        incident_id: str,
        options: Dict[str, Any]
    ):
        lock = await self._get_incident_lock(incident_id)
        async with lock:
            logger.info(f"Worker started investigation {investigation_id} for incident {incident_id}...")
            
            # Update record to running
            rec = await self.repo.investigations.get(investigation_id)
            if not rec:
                logger.error(f"Cannot find investigation {investigation_id} to run.")
                return

            rec.status = "running"
            rec.started_at = current_utc_iso()
            rec.current_stage = "initializing_graph"
            rec.progress_percentage = 5
            await self.repo.investigations.update(rec)

            try:
                # Build compiled LangGraph workflow
                graph = build_investigation_graph(self.repo)

                initial_state = {
                    "investigation_id": investigation_id,
                    "incident_id": incident_id,
                    "options": options,
                    "current_stage": "starting",
                    "progress_percentage": 5,
                    "status": "running",
                    "errors": [],
                    "warnings": [],
                    "tool_calls": [],
                    "audit_events": []
                }

                # Stream or invoke workflow
                final_state = await graph.ainvoke(initial_state)

                if final_state.get("status") == "failed" or final_state.get("errors"):
                    logger.warning(f"Investigation {investigation_id} finished with errors: {final_state.get('errors')}")
                    rec = await self.repo.investigations.get(investigation_id)
                    if rec:
                        rec.status = "failed"
                        rec.current_stage = "failed"
                        rec.errors = final_state.get("errors", ["Unknown failure in workflow execution."])
                        rec.completed_at = current_utc_iso()
                        await self.repo.investigations.update(rec)
                else:
                    logger.info(f"Investigation {investigation_id} successfully completed and verified.")

            except Exception as e:
                err_detail = f"Unhandled error in investigation worker: {str(e)}\n{traceback.format_exc()}"
                logger.error(err_detail)
                rec = await self.repo.investigations.get(investigation_id)
                if rec:
                    rec.status = "failed"
                    rec.current_stage = "failed"
                    rec.errors = [str(e)]
                    rec.completed_at = current_utc_iso()
                    await self.repo.investigations.update(rec)
