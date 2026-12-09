import uuid
from typing import Dict, Any, List, Optional, Tuple
from app.repositories.interfaces import IRepositoryContainer
from app.schemas.incident_schema import Incident
from app.schemas.investigation_schema import DiagnosticResult
from app.schemas.common import AuditEvent, current_utc_iso
from app.services.historical_service import HistoricalService


# Strict whitelist of approved diagnostic tool names
APPROVED_TOOLS = {
    "get_host_metrics",
    "get_recent_alerts",
    "check_disk_capacity",
    "check_cpu_memory_pressure",
    "check_network_health",
    "search_historical_incidents",
    "check_service_dependencies",
}


class ToolRegistry:
    """
    Strict registered diagnostic tools for datacenter incident triage.
    All executions are audited and strictly bound to approved tool signatures.
    """

    @classmethod
    async def execute_tool(
        cls,
        tool_name: str,
        incident: Incident,
        repo: IRepositoryContainer,
        extra_args: Optional[Dict[str, Any]] = None
    ) -> Tuple[DiagnosticResult, AuditEvent]:
        extra_args = extra_args or {}

        if tool_name not in APPROVED_TOOLS:
            err_msg = f"Security Violation: Tool '{tool_name}' is not in the approved diagnostic registry."
            audit = AuditEvent(
                event_id=f"audit-{uuid.uuid4().hex[:8]}",
                timestamp=current_utc_iso(),
                event_type="tool_call_rejected",
                actor="OpsGenie-SafetyEngine",
                details={"tool_name": tool_name, "error": err_msg}
            )
            return DiagnosticResult(
                tool_name=tool_name,
                status="error",
                observations="Tool execution blocked by safety policy.",
                evidence_ids=[],
                relevant_metrics={},
                timestamp=current_utc_iso(),
                errors=err_msg
            ), audit

        try:
            if tool_name == "get_host_metrics":
                res = await cls._get_host_metrics(incident, repo, extra_args)
            elif tool_name == "get_recent_alerts":
                res = await cls._get_recent_alerts(incident, repo, extra_args)
            elif tool_name == "check_disk_capacity":
                res = await cls._check_disk_capacity(incident, repo, extra_args)
            elif tool_name == "check_cpu_memory_pressure":
                res = await cls._check_cpu_memory_pressure(incident, repo, extra_args)
            elif tool_name == "check_network_health":
                res = await cls._check_network_health(incident, repo, extra_args)
            elif tool_name == "search_historical_incidents":
                res = await cls._search_historical_incidents(incident, repo, extra_args)
            elif tool_name == "check_service_dependencies":
                res = await cls._check_service_dependencies(incident, repo, extra_args)
            else:
                raise ValueError(f"Unhandled tool: {tool_name}")

            audit = AuditEvent(
                event_id=f"audit-{uuid.uuid4().hex[:8]}",
                timestamp=current_utc_iso(),
                event_type="tool_execution",
                actor="OpsGenie-DiagnosticWorker",
                details={
                    "tool_name": tool_name,
                    "target_host": incident.host,
                    "status": res.status,
                    "observations_summary": res.observations[:120] if res.observations else "",
                    "errors": res.errors
                }
            )
            return res, audit

        except Exception as e:
            audit = AuditEvent(
                event_id=f"audit-{uuid.uuid4().hex[:8]}",
                timestamp=current_utc_iso(),
                event_type="tool_execution_failed",
                actor="OpsGenie-DiagnosticWorker",
                details={"tool_name": tool_name, "error": str(e)}
            )
            return DiagnosticResult(
                tool_name=tool_name,
                status="error",
                observations=f"Execution failed: {str(e)}",
                evidence_ids=[],
                relevant_metrics={},
                timestamp=current_utc_iso(),
                errors=str(e)
            ), audit

    @classmethod
    async def _get_host_metrics(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        metrics = incident.metrics or {}
        if not metrics:
            return DiagnosticResult(
                tool_name="get_host_metrics",
                status="unavailable",
                observations=f"No active telemetry metrics recorded on host '{incident.host}'.",
                evidence_ids=[],
                relevant_metrics={},
                timestamp=current_utc_iso()
            )
        evidence_id = f"ev-metric-{incident.id}"
        return DiagnosticResult(
            tool_name="get_host_metrics",
            status="success",
            observations=f"Retrieved host telemetry stream for {incident.host} in rack {incident.rack}: {list(metrics.keys())}",
            evidence_ids=[evidence_id],
            relevant_metrics=metrics,
            timestamp=current_utc_iso()
        )

    @classmethod
    async def _get_recent_alerts(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        alerts = await repo.alerts.list(limit=50, host=incident.host)
        if not alerts:
            return DiagnosticResult(
                tool_name="get_recent_alerts",
                status="success",
                observations=f"No recent alerts found specifically for host '{incident.host}'.",
                evidence_ids=[],
                relevant_metrics={"alert_count": 0},
                timestamp=current_utc_iso()
            )
        evidence_ids = [f"ev-alert-{a.id}" for a in alerts]
        return DiagnosticResult(
            tool_name="get_recent_alerts",
            status="success",
            observations=f"Fetched {len(alerts)} alerts targeting {incident.host} with severities {[a.severity for a in alerts[:5]]}",
            evidence_ids=evidence_ids,
            relevant_metrics={"alert_count": len(alerts), "severities": [a.severity for a in alerts]},
            timestamp=current_utc_iso()
        )

    @classmethod
    async def _check_disk_capacity(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        metrics = incident.metrics or {}
        disk_pct = metrics.get("disk_usage_pct")
        wal_mb = metrics.get("wal_growth_rate_mb_min")
        
        if disk_pct is None:
            return DiagnosticResult(
                tool_name="check_disk_capacity",
                status="unavailable",
                observations=f"Disk capacity counters unavailable on host {incident.host}.",
                evidence_ids=[],
                relevant_metrics={},
                timestamp=current_utc_iso()
            )

        status = "success"
        ev_ids = ["ev-disk-capacity"]
        obs = f"Mount capacity utilization: {disk_pct}%."
        if disk_pct > 90.0:
            obs += f" CRITICAL disk exhaustion danger detected (< 10% headroom). WAL rate: {wal_mb or 'N/A'} MB/min."
        return DiagnosticResult(
            tool_name="check_disk_capacity",
            status=status,
            observations=obs,
            evidence_ids=ev_ids,
            relevant_metrics={"disk_usage_pct": disk_pct, "wal_growth_mb_min": wal_mb},
            timestamp=current_utc_iso()
        )

    @classmethod
    async def _check_cpu_memory_pressure(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        metrics = incident.metrics or {}
        cpu = metrics.get("cpu_utilization_pct")
        mem = metrics.get("memory_used_pct")
        swap = metrics.get("swap_used_pct")

        if cpu is None and mem is None:
            return DiagnosticResult(
                tool_name="check_cpu_memory_pressure",
                status="unavailable",
                observations=f"CPU and memory metrics not registered for host {incident.host}.",
                evidence_ids=[],
                relevant_metrics={},
                timestamp=current_utc_iso()
            )

        obs = []
        ev_ids = []
        if cpu is not None:
            obs.append(f"CPU utilization at {cpu}%")
            if cpu > 90.0:
                ev_ids.append("ev-cpu-saturation")
        if mem is not None:
            obs.append(f"RAM memory at {mem}% (Swap: {swap or 0}%)")
            if mem > 90.0:
                ev_ids.append("ev-memory-pressure")

        return DiagnosticResult(
            tool_name="check_cpu_memory_pressure",
            status="success",
            observations="; ".join(obs),
            evidence_ids=ev_ids,
            relevant_metrics={"cpu_pct": cpu, "memory_pct": mem, "swap_pct": swap},
            timestamp=current_utc_iso()
        )

    @classmethod
    async def _check_network_health(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        metrics = incident.metrics or {}
        rx_drop = metrics.get("rx_dropped_per_sec")
        retrans = metrics.get("tcp_retransmit_pct")

        if rx_drop is None and retrans is None:
            return DiagnosticResult(
                tool_name="check_network_health",
                status="unavailable",
                observations=f"Network interface counters unavailable on {incident.host}.",
                evidence_ids=[],
                relevant_metrics={},
                timestamp=current_utc_iso()
            )

        obs = f"RX frame drop rate: {rx_drop or 0} drops/sec, TCP retransmits: {retrans or 0}%."
        return DiagnosticResult(
            tool_name="check_network_health",
            status="success",
            observations=obs,
            evidence_ids=["ev-network-health"] if (rx_drop and rx_drop > 50) else [],
            relevant_metrics={"rx_dropped_per_sec": rx_drop, "tcp_retransmit_pct": retrans},
            timestamp=current_utc_iso()
        )

    @classmethod
    async def _search_historical_incidents(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        matches = await HistoricalService.retrieve_matches(incident, repo)
        if not matches:
            return DiagnosticResult(
                tool_name="search_historical_incidents",
                status="success",
                observations="No previous historical incidents exceeded similarity threshold.",
                evidence_ids=[],
                relevant_metrics={"match_count": 0},
                timestamp=current_utc_iso()
            )

        top = matches[0]
        return DiagnosticResult(
            tool_name="search_historical_incidents",
            status="success",
            observations=f"Found {len(matches)} historical incident matches. Top match: {top.incident_id} ('{top.title}') similarity: {top.similarity_score}",
            evidence_ids=[m.incident_id for m in matches],
            relevant_metrics={"match_count": len(matches), "top_score": top.similarity_score},
            timestamp=current_utc_iso()
        )

    @classmethod
    async def _check_service_dependencies(cls, incident: Incident, repo: IRepositoryContainer, args: Dict[str, Any]) -> DiagnosticResult:
        # Topology dependency map for data center services
        deps_map = {
            "payment-gateway": ["auth-worker", "postgres-primary", "cache-layer"],
            "inventory-api": ["postgres-primary", "cache-layer"],
            "edge-api-gateway": ["payment-gateway", "inventory-api", "auth-worker"],
            "cache-layer": [],
            "postgres-primary": ["storage-subsystem"],
            "auth-worker": ["postgres-primary"],
            "compute-cluster": []
        }
        deps = deps_map.get(incident.service, [])
        return DiagnosticResult(
            tool_name="check_service_dependencies",
            status="success",
            observations=f"Service '{incident.service}' has {len(deps)} direct upstream/downstream dependencies: {deps}",
            evidence_ids=[],
            relevant_metrics={"dependencies": deps, "count": len(deps)},
            timestamp=current_utc_iso()
        )
