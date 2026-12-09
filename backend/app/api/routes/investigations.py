from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from app.repositories import get_repository_container
from app.repositories.interfaces import IRepositoryContainer
from app.services.investigation_service import InvestigationService
from app.schemas.investigation_schema import InvestigationStatusResponse, ActionApprovalRequest
from app.schemas.common import AuditEvent, current_utc_iso

router = APIRouter()


@router.get("/investigations/{investigation_id}", response_model=InvestigationStatusResponse)
async def get_investigation_status(
    investigation_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    service = InvestigationService(repo)
    return await service.get_investigation_status(investigation_id)


@router.post("/investigations/{investigation_id}/approve-action/{action_id}")
async def approve_remediation_action(
    investigation_id: str,
    action_id: str,
    req: ActionApprovalRequest,
    repo: IRepositoryContainer = Depends(get_repository_container)
) -> Dict[str, Any]:
    """
    Records an approval or rejection decision for a remediation recommendation.
    """
    inv = await repo.investigations.get(investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail=f"Investigation '{investigation_id}' not found.")

    if not inv.report:
        raise HTTPException(status_code=400, detail="Investigation report has not completed yet.")

    target_rec = next((r for r in inv.report.recommendations if r.action_id == action_id), None)
    if not target_rec:
        raise HTTPException(status_code=404, detail=f"Action '{action_id}' not found in report.")

    target_rec.status = "approved" if req.approved else "rejected"

    audit = AuditEvent(
        event_id=f"audit-approval-{action_id}",
        timestamp=current_utc_iso(),
        event_type="action_approval_decision",
        actor=req.approver,
        details={
            "action_id": action_id,
            "approved": req.approved,
            "notes": req.notes,
            "title": target_rec.title
        }
    )
    inv.report.audit_references.append(audit)
    await repo.investigations.save_report(investigation_id, inv.report)

    return {
        "investigation_id": investigation_id,
        "action_id": action_id,
        "status": target_rec.status,
        "approver": req.approver,
        "message": f"Remediation action {action_id} was successfully {target_rec.status}."
    }
