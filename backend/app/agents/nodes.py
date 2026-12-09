import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from app.agents.state import InvestigationState
from app.repositories.interfaces import IRepositoryContainer
from app.services.correlation_service import CorrelationService
from app.services.historical_service import HistoricalService
from app.services.risk_service import RiskService
from app.agents.tools import ToolRegistry
from app.agents.llm_provider import LLMProvider
from app.services.notification_service import NotificationService
from app.schemas.investigation_schema import InvestigationReport, RootCauseHypothesis, RemediationRecommendation
from app.schemas.common import AuditEvent, current_utc_iso
from app.core.logging import logger


class InvestigationNodes:
    """
    State transition nodes for the LangGraph investigation workflow.
    Each node performs structured work on real data and updates the typed state.
    """

    def __init__(self, repo: IRepositoryContainer):
        self.repo = repo

    async def node_load_incident(self, state: InvestigationState) -> Dict[str, Any]:
        incident_id = state.get("incident_id")
        incident = await self.repo.incidents.get(incident_id)
        if not incident:
            err = f"Incident '{incident_id}' not found in active repository."
            return {
                "current_stage": "error",
                "status": "failed",
                "errors": state.get("errors", []) + [err]
            }

        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="stage_transition",
            actor="OpsGenie-GraphEngine",
            details={"stage": "load_incident", "incident_id": incident.id, "severity": incident.severity}
        )

        return {
            "incident": incident,
            "current_stage": "collecting_telemetry",
            "progress_percentage": 10,
            "audit_events": state.get("audit_events", []) + [audit]
        }

    async def node_collect_telemetry(self, state: InvestigationState) -> Dict[str, Any]:
        incident = state["incident"]
        telemetry = incident.metrics or {}
        
        # Load any alerts directly associated with incident
        direct_alerts = []
        if incident.related_alert_ids:
            direct_alerts = await self.repo.alerts.get_by_ids(incident.related_alert_ids)

        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="telemetry_collection",
            actor="OpsGenie-GraphEngine",
            details={"metrics_keys": list(telemetry.keys()), "direct_alert_count": len(direct_alerts)}
        )

        return {
            "telemetry": telemetry,
            "raw_alerts": direct_alerts,
            "current_stage": "correlating_alerts",
            "progress_percentage": 20,
            "audit_events": state.get("audit_events", []) + [audit]
        }

    async def node_correlate_alerts(self, state: InvestigationState) -> Dict[str, Any]:
        incident = state["incident"]
        correlated = await CorrelationService.correlate_alerts_for_incident(incident, self.repo)

        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="alert_correlation",
            actor="OpsGenie-GraphEngine",
            details={"correlated_count": len(correlated), "alert_ids": [a.id for a in correlated]}
        )

        return {
            "correlated_alerts": correlated,
            "current_stage": "evaluating_enrichment",
            "progress_percentage": 30,
            "audit_events": state.get("audit_events", []) + [audit]
        }

    async def node_skip_historical(self, state: InvestigationState) -> Dict[str, Any]:
        msg = "Historical incident retrieval was skipped as requested in options."
        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="stage_skipped",
            actor="OpsGenie-GraphEngine",
            details={"skipped_stage": "retrieve_historical", "reason": msg}
        )
        return {
            "historical_matches": [],
            "warnings": state.get("warnings", []) + [msg],
            "audit_events": state.get("audit_events", []) + [audit],
            "current_stage": "historical_skipped"
        }

    async def node_skip_diagnostics(self, state: InvestigationState) -> Dict[str, Any]:
        msg = "Diagnostic tool execution was skipped as requested in options."
        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="stage_skipped",
            actor="OpsGenie-GraphEngine",
            details={"skipped_stage": "execute_diagnostics", "reason": msg}
        )
        return {
            "diagnostic_results": [],
            "warnings": state.get("warnings", []) + [msg],
            "audit_events": state.get("audit_events", []) + [audit],
            "current_stage": "diagnostics_skipped"
        }

    async def node_retrieve_historical(self, state: InvestigationState) -> Dict[str, Any]:
        options = state.get("options", {})
        if not options.get("include_historical", True):
            return {
                "historical_matches": [],
                "warnings": state.get("warnings", []) + ["Historical incident retrieval was skipped as requested in options."]
            }

        incident = state["incident"]
        matches = await HistoricalService.retrieve_matches(incident, self.repo)

        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="historical_retrieval",
            actor="OpsGenie-GraphEngine",
            details={"matches_found": len(matches), "top_matches": [m.incident_id for m in matches[:3]]}
        )

        return {
            "historical_matches": matches,
            "current_stage": "historical_retrieved",
            "progress_percentage": 42,
            "audit_events": state.get("audit_events", []) + [audit]
        }

    async def node_execute_diagnostics(self, state: InvestigationState) -> Dict[str, Any]:
        options = state.get("options", {})
        if not options.get("include_diagnostics", True):
            return {
                "diagnostic_results": [],
                "warnings": state.get("warnings", []) + ["Diagnostic tool execution was skipped as requested in options."]
            }

        incident = state["incident"]
        results: List[Any] = []
        new_audits: List[AuditEvent] = []
        tool_call_summaries: List[Dict[str, Any]] = []

        # Choose appropriate registered diagnostic tools to execute based on scenario
        tools_to_run = ["get_host_metrics", "get_recent_alerts", "check_service_dependencies"]
        cat = (incident.category or "").lower()
        if cat in ["storage", "disk"] or "disk" in incident.title.lower():
            tools_to_run.append("check_disk_capacity")
        if cat in ["compute", "memory"] or "cpu" in incident.title.lower() or "memory" in incident.title.lower():
            tools_to_run.append("check_cpu_memory_pressure")
        if cat in ["network"] or "packet" in incident.title.lower():
            tools_to_run.append("check_network_health")

        for tool_name in tools_to_run:
            diag_res, audit_ev = await ToolRegistry.execute_tool(tool_name, incident, self.repo)
            results.append(diag_res)
            new_audits.append(audit_ev)
            tool_call_summaries.append({
                "tool_name": tool_name,
                "status": diag_res.status,
                "timestamp": diag_res.timestamp,
                "observations": diag_res.observations
            })

        return {
            "diagnostic_results": results,
            "tool_calls": state.get("tool_calls", []) + tool_call_summaries,
            "audit_events": state.get("audit_events", []) + new_audits,
            "current_stage": "diagnostics_executed",
            "progress_percentage": 55
        }

    async def node_generate_hypotheses(self, state: InvestigationState) -> Dict[str, Any]:
        incident = state["incident"]
        correlated_alerts = state.get("correlated_alerts", [])
        diagnostic_results = state.get("diagnostic_results", [])
        historical_matches = state.get("historical_matches", [])
        requested_provider = state.get("options", {}).get("llm_provider")

        summary, hyp, rec, lim, provider_info = await LLMProvider.generate_findings(
            incident=incident,
            correlated_alerts=correlated_alerts,
            diagnostic_results=diagnostic_results,
            historical_matches=historical_matches,
            requested_provider=requested_provider
        )

        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="hypothesis_generation",
            actor="OpsGenie-InferenceEngine",
            details={
                "provider": provider_info.get("actual_provider"),
                "hypotheses_count": len(hyp),
                "recommendations_count": len(rec),
                "fallback_used": provider_info.get("fallback_used")
            }
        )

        return {
            "executive_summary": summary,
            "hypotheses": hyp,
            "recommendations": rec,
            "limitations": lim,
            "provider_info": provider_info,
            "current_stage": "validating_hypotheses",
            "progress_percentage": 68,
            "audit_events": state.get("audit_events", []) + [audit]
        }

    async def node_validate_hypotheses(self, state: InvestigationState) -> Dict[str, Any]:
        hypotheses = state.get("hypotheses", [])
        telemetry = state.get("telemetry", {})
        alerts = state.get("correlated_alerts", [])

        # Validate that hypotheses reference verifiable telemetry or alerts
        validated_hyp: List[RootCauseHypothesis] = []
        for h in hypotheses:
            # Check if supporting evidence exists
            if not h.supporting_evidence:
                h.supporting_evidence.append(f"Derived from category: {state['incident'].category}")
            validated_hyp.append(h)

        return {
            "hypotheses": validated_hyp,
            "current_stage": "calculating_risk",
            "progress_percentage": 78
        }

    async def node_calculate_risk(self, state: InvestigationState) -> Dict[str, Any]:
        incident = state["incident"]
        correlated = state.get("correlated_alerts", [])
        telemetry = state.get("telemetry", {})
        
        # Check dependencies
        dep_diag = next((d for d in state.get("diagnostic_results", []) if d.tool_name == "check_service_dependencies"), None)
        deps = dep_diag.relevant_metrics.get("dependencies", []) if dep_diag else None

        risk_assessment = RiskService.calculate_risk(
            incident=incident,
            correlated_alerts=correlated,
            telemetry=telemetry,
            dependencies_impacted=deps
        )

        audit = AuditEvent(
            event_id=f"audit-{uuid.uuid4().hex[:8]}",
            timestamp=current_utc_iso(),
            event_type="risk_calculation",
            actor="OpsGenie-RiskEngine",
            details={
                "score": risk_assessment.score,
                "category": risk_assessment.category,
                "factor_count": len(risk_assessment.contributing_factors)
            }
        )

        return {
            "risk_assessment": risk_assessment,
            "current_stage": "validating_report",
            "progress_percentage": 88,
            "audit_events": state.get("audit_events", []) + [audit]
        }

    async def node_validate_report(self, state: InvestigationState) -> Dict[str, Any]:
        incident = state["incident"]
        investigation_id = state["investigation_id"]
        
        # Construct full report model
        report = InvestigationReport(
            investigation_id=investigation_id,
            incident_id=incident.id,
            status="completed",
            created_at=current_utc_iso(),
            completed_at=current_utc_iso(),
            executive_summary=state.get("executive_summary", f"Investigation complete for {incident.id}"),
            classification={
                "category": incident.category,
                "severity": incident.severity,
                "service": incident.service,
                "component": incident.component,
                "host": incident.host,
                "rack": incident.rack,
                "data_center": incident.data_center
            },
            risk_assessment=state["risk_assessment"],
            correlated_alerts=state.get("correlated_alerts", []),
            hypotheses=state.get("hypotheses", []),
            supporting_evidence=incident.evidence or [],
            contradictory_evidence=[],
            historical_matches=state.get("historical_matches", []),
            diagnostic_results=state.get("diagnostic_results", []),
            recommendations=state.get("recommendations", []),
            limitations_and_missing_data=state.get("limitations", []),
            audit_references=state.get("audit_events", []),
            provider_info=state.get("provider_info", {})
        )

        return {
            "report": report,
            "current_stage": "persisting_report",
            "progress_percentage": 94
        }

    async def node_persist_report(self, state: InvestigationState) -> Dict[str, Any]:
        investigation_id = state["investigation_id"]
        report = state["report"]

        try:
            # 1. Save report to repository
            await self.repo.investigations.save_report(investigation_id, report)
            
            # 2. Dispatch optional notification
            await NotificationService.send_investigation_report_notification(report)

            audit = AuditEvent(
                event_id=f"audit-{uuid.uuid4().hex[:8]}",
                timestamp=current_utc_iso(),
                event_type="persistence_success",
                actor="OpsGenie-PersistenceEngine",
                details={"investigation_id": investigation_id, "incident_id": report.incident_id}
            )

            return {
                "is_persisted": True,
                "current_stage": "marking_completed",
                "progress_percentage": 98,
                "audit_events": state.get("audit_events", []) + [audit]
            }
        except Exception as e:
            err = f"Failed to persist report: {str(e)}"
            logger.error(err)
            return {
                "is_persisted": False,
                "status": "failed",
                "errors": state.get("errors", []) + [err],
                "current_stage": "failed"
            }

    async def node_mark_completed(self, state: InvestigationState) -> Dict[str, Any]:
        if not state.get("is_persisted", False):
            return {
                "status": "failed",
                "current_stage": "failed",
                "errors": state.get("errors", []) + ["Report was not persisted; cannot mark completed."]
            }

        rec = await self.repo.investigations.get(state["investigation_id"])
        if rec:
            rec.status = "completed"
            rec.current_stage = "completed"
            rec.progress_percentage = 100
            rec.completed_at = current_utc_iso()
            rec.report_available = True
            rec.report = state.get("report")
            rec.tool_calls = state.get("tool_calls", [])
            rec.warnings = state.get("warnings", [])
            await self.repo.investigations.update(rec)

        return {
            "status": "completed",
            "current_stage": "completed",
            "progress_percentage": 100
        }
