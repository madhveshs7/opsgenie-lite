import re
import uuid
from collections import Counter
from typing import List, Dict, Any, Optional, Tuple

from app.repositories.interfaces import IRepositoryContainer
from app.schemas.incident_schema import Incident, IncidentFilter
from app.schemas.alert_schema import Alert
from app.schemas.dataset_schema import DatasetAnalysisReport, DatasetProblem
from app.schemas.chat_schema import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatEvidenceRef,
    ChatTurn,
    ChatSessionHistory,
)
from app.schemas.common import current_utc_iso
from app.services.dataset_service import DatasetService
from app.services.correlation_service import CorrelationService
from app.services.historical_service import HistoricalService
from app.services.risk_service import RiskService
from app.agents.rules_engine import DeterministicRulesEngine
from app.core.config import settings


class ChatService:
    """
    Conversational Problem-Finder & Dataset Analysis Chatbot.
    Grounds all responses in live repository records, DatasetAnalysisReport findings,
    and deterministic triage engines (zero fabricated metrics or IDs).
    """

    def __init__(self, repo: IRepositoryContainer):
        self.repo = repo
        self.dataset_service = DatasetService(repo)

    async def get_session(self, session_id: str) -> Optional[ChatSessionHistory]:
        return await self.repo.chats.get_session(session_id)

    async def clear_session(self, session_id: str) -> bool:
        return await self.repo.chats.delete_session(session_id)

    async def get_suggested_prompts(
        self,
        dataset_id: Optional[str] = None,
        incident_id: Optional[str] = None
    ) -> List[str]:
        prompts = [
            "What are the top problems in this dataset?",
            "Give me a complete dataset analysis summary and health score.",
            "Which host and service have the most critical failures?",
            "Show me all metric anomalies and threshold breaches.",
        ]
        if incident_id:
            prompts.insert(0, f"Analyze root causes and fixes for {incident_id}")
        else:
            incidents, _ = await self.repo.incidents.list(IncidentFilter(is_historical=False, page=1, page_size=5))
            if incidents:
                prompts.append(f"How do I fix {incidents[0].id} ({incidents[0].service})?")
        prompts.append("Summarize the OpsGenie-Lite project architecture and FastAPI endpoints.")
        return prompts

    async def handle_message(self, req: ChatMessageRequest) -> ChatMessageResponse:
        session_id = req.session_id or f"chat-{uuid.uuid4().hex[:10]}"
        session = await self.repo.chats.get_session(session_id)
        if not session:
            session = ChatSessionHistory(
                session_id=session_id,
                dataset_id=req.dataset_id,
                incident_id=req.incident_id,
            )

        # Resolve dataset context
        datasets = await self.dataset_service.list_datasets()
        target_dataset_id = req.dataset_id or session.dataset_id
        if not target_dataset_id:
            active_ds = next((d for d in datasets if d.is_active_pool), None)
            target_dataset_id = active_ds.dataset_id if active_ds else "active"

        analysis = await self.dataset_service.analyze_dataset(target_dataset_id)
        all_incidents, _ = await self.repo.incidents.list(IncidentFilter(is_historical=None, page=1, page_size=500))
        all_alerts = await self.repo.alerts.list(limit=500)

        # Filter to dataset scope if dataset has specific IDs
        target_inc_ids: Optional[set] = None
        if target_dataset_id != "active":
            ds_obj = next((d for d in datasets if d.dataset_id == target_dataset_id), None)
            if ds_obj and ds_obj.incident_ids:
                target_inc_ids = set(ds_obj.incident_ids)

        scoped_incidents = (
            [i for i in all_incidents if i.id in target_inc_ids]
            if target_inc_ids is not None
            else all_incidents
        )
        if not scoped_incidents:
            scoped_incidents = all_incidents

        # Detect referenced incident (from message text, request param, or session memory)
        matched_incident = self._find_referenced_incident(
            req.message, scoped_incidents, req.incident_id or session.incident_id
        )

        # Classify user intent
        intent = self._classify_intent(req.message, matched_incident is not None)

        # Build grounded response
        reply, problems_hl, evidence_refs, followups = await self._generate_grounded_reply(
            intent=intent,
            message=req.message,
            analysis=analysis,
            incidents=scoped_incidents,
            alerts=all_alerts,
            matched_incident=matched_incident,
        )

        # Provider tracking (rules-first deterministic safety)
        requested_provider = (req.llm_provider or settings.LLM_PROVIDER or "rules").lower()
        provider_info = {
            "requested_provider": requested_provider,
            "actual_provider": "rules",
            "fallback_used": requested_provider != "rules" and not settings.LLM_API_KEY,
            "fallback_reason": (
                f"No LLM_API_KEY configured for '{requested_provider}'; used grounded deterministic chat analyzer."
                if (requested_provider != "rules" and not settings.LLM_API_KEY)
                else None
            ),
        }

        now = current_utc_iso()
        session.dataset_id = target_dataset_id
        if matched_incident:
            session.incident_id = matched_incident.id
        session.updated_at = now
        session.messages.append(ChatTurn(role="user", content=req.message, timestamp=now))
        session.messages.append(
            ChatTurn(
                role="assistant",
                content=reply,
                timestamp=now,
                intent=intent,
                evidence_refs=evidence_refs,
                problems_highlighted=problems_hl,
            )
        )
        await self.repo.chats.save_session(session)

        return ChatMessageResponse(
            session_id=session_id,
            reply=reply,
            intent=intent,
            dataset_id=target_dataset_id,
            incident_id=matched_incident.id if matched_incident else session.incident_id,
            problems_highlighted=problems_hl,
            evidence_refs=evidence_refs,
            suggested_followups=followups,
            provider_info=provider_info,
            timestamp=now,
        )

    def _find_referenced_incident(
        self,
        message: str,
        incidents: List[Incident],
        fallback_incident_id: Optional[str]
    ) -> Optional[Incident]:
        msg_lower = message.lower()

        # 1. Exact ID match in message
        for inc in incidents:
            if inc.id.lower() in msg_lower:
                return inc

        # 2. Service or host match when user asks about a specific incident/fix
        for inc in incidents:
            if not inc.is_historical and (
                inc.service.lower() in msg_lower or inc.host.lower() in msg_lower
            ):
                # Only treat as single-incident focus if message isn't asking for dataset-wide ranking
                if not any(w in msg_lower for w in ("which service", "which host", "dataset", "all ", "top problems")):
                    return inc

        # 3. Follow-up question referencing previous incident in session
        if fallback_incident_id and any(
            w in msg_lower for w in ("this incident", "fix it", "remediate it", "root cause", "risk score", "how do i fix")
        ):
            for inc in incidents:
                if inc.id == fallback_incident_id:
                    return inc

        return None

    @staticmethod
    def _classify_intent(message: str, has_matched_incident: bool) -> str:
        m = message.lower()

        if any(k in m for k in ("architecture", "project", "fastapi", "endpoint", "how does opsgenie", "system health")):
            return "project_architecture"

        if has_matched_incident and any(
            k in m for k in ("fix", "remediat", "mitigat", "resolve", "root cause", "why", "explain", "analyze", "investigat", "risk", "tell me about", "status")
        ):
            return "incident_detail"

        if has_matched_incident and re.search(r"\b(inc|bf|k8s|dc|hist)-[a-z0-9-]+\b", m):
            return "incident_detail"

        if any(k in m for k in ("problem", "issue", "wrong", "fail", "critical", "p0", "bottleneck", "trouble", "grab")):
            return "dataset_problems"

        if any(k in m for k in ("host", "server", "node", "service", "hotspot", "most ", "worst", "riskiest")):
            return "host_hotspot"

        if any(k in m for k in ("metric", "anomal", "spike", "threshold", "alert", "cpu", "memory", "disk", "latency", "thermal", "network")):
            return "metric_anomalies"

        if any(k in m for k in ("remediat", "fix", "recommend", "action", "solution")):
            return "remediation"

        return "dataset_summary"

    async def _generate_grounded_reply(
        self,
        intent: str,
        message: str,
        analysis: DatasetAnalysisReport,
        incidents: List[Incident],
        alerts: List[Alert],
        matched_incident: Optional[Incident],
    ) -> Tuple[str, List[DatasetProblem], List[ChatEvidenceRef], List[str]]:
        evidence_refs: List[ChatEvidenceRef] = []
        problems_hl: List[DatasetProblem] = []

        if intent == "incident_detail" and matched_incident is not None:
            correlated = await CorrelationService.correlate_alerts_for_incident(matched_incident, self.repo)
            historical = await HistoricalService.retrieve_matches(matched_incident, self.repo)
            risk = RiskService.calculate_risk(matched_incident, correlated, matched_incident.metrics)
            summary, hypotheses, recs, _ = DeterministicRulesEngine.analyze(
                matched_incident, correlated, [], historical
            )

            # Also check if a full investigation report already ran
            latest_inv = await self.repo.investigations.get_latest_by_incident(matched_incident.id)
            if latest_inv and latest_inv.report:
                risk = latest_inv.report.risk_assessment
                hypotheses = latest_inv.report.hypotheses
                recs = latest_inv.report.recommendations

            lines = [
                f"### Incident Analysis: `{matched_incident.id}` — {matched_incident.title}",
                f"- **Severity / Status**: {matched_incident.severity} / {matched_incident.status} (`{matched_incident.category}`)",
                f"- **Service & Host**: `{matched_incident.service}` on `{matched_incident.host}` ({matched_incident.data_center}, {matched_incident.rack})",
                f"- **Deterministic Risk Score**: **{risk.score}/100 ({risk.category})** — {risk.explanation}",
            ]

            if hypotheses:
                top_h = hypotheses[0]
                lines.append(f"\n**Primary Root-Cause Hypothesis** (confidence {int(top_h.confidence * 100)}%):")
                lines.append(f"- {top_h.cause}: {top_h.explanation}")
                for ev in top_h.supporting_evidence[:3]:
                    lines.append(f"  - Evidence: {ev}")

            if recs:
                lines.append("\n**Recommended Remediations**:")
                for r in recs[:3]:
                    gate = "Approval Required" if r.approval_required else "Safe Diagnostic"
                    lines.append(f"- **[{r.risk_level} | {gate}]** `{r.action_id}`: {r.title} — {r.description}")
                    evidence_refs.append(
                        ChatEvidenceRef(
                            ref_type="recommendation",
                            id=r.action_id,
                            label=r.title,
                            detail=f"{r.risk_level} risk ({gate})",
                        )
                    )

            if historical:
                top_m = historical[0]
                lines.append(
                    f"\n**Closest Historical Match**: `{top_m.incident_id}` ({int(top_m.similarity_score * 100)}% similarity) — "
                    f"{top_m.resolution_summary or top_m.title}"
                )

            evidence_refs.insert(
                0,
                ChatEvidenceRef(
                    ref_type="incident",
                    id=matched_incident.id,
                    label=matched_incident.title,
                    detail=f"Risk {risk.score}/100 ({risk.category})",
                ),
            )
            for alt in correlated[:3]:
                evidence_refs.append(
                    ChatEvidenceRef(
                        ref_type="alert",
                        id=alt.id,
                        label=f"{alt.metric_name}: {alt.observed_value}",
                        detail=alt.description,
                    )
                )

            followups = [
                f"What alerts are correlated with {matched_incident.id}?",
                "What are the other top problems in this dataset?",
                "Which host has the highest risk in this dataset?",
            ]
            return "\n".join(lines), [], evidence_refs, followups

        if intent == "dataset_problems":
            problems_hl = analysis.problems[:5]
            s = analysis.summary
            lines = [
                f"### Top Problems Detected in **{analysis.dataset_name}**",
                f"- **Dataset Health Score**: **{s.health_score}/100** across {s.active_incidents} active incident(s) and {s.total_alerts} alert(s).",
            ]
            if not problems_hl:
                lines.append("\nNo major problem clusters or critical bottlenecks were detected in this dataset.")
            else:
                for idx, p in enumerate(problems_hl, start=1):
                    lines.append(
                        f"\n**{idx}. [{p.severity} | Impact {p.impact_score}/100] {p.title}**"
                    )
                    lines.append(f"- **Pattern**: {p.root_cause_pattern}")
                    lines.append(f"- **Affected**: Services: {', '.join(p.affected_services) or 'N/A'} | Hosts: {', '.join(p.affected_hosts) or 'N/A'}")
                    lines.append(f"- **Recommended Action**: {p.recommended_action}")
                    evidence_refs.append(
                        ChatEvidenceRef(
                            ref_type="problem",
                            id=p.problem_id,
                            label=p.title,
                            detail=f"Impact {p.impact_score}/100 ({p.severity})",
                        )
                    )

            followups = [
                f"Analyze {problems_hl[0].affected_incident_ids[0]}" if (problems_hl and problems_hl[0].affected_incident_ids) else "Show metric anomalies",
                "Which host and service are failing most?",
                "What remediation steps should I take first?",
            ]
            return "\n".join(lines), problems_hl, evidence_refs, followups

        if intent == "host_hotspot":
            eval_pool = [i for i in incidents if not i.is_historical] or incidents
            svc_counts = Counter(i.service for i in eval_pool)
            host_counts = Counter(i.host for i in eval_pool)
            lines = [
                f"### Service & Host Hotspots in **{analysis.dataset_name}**",
                f"- **Riskiest Service**: `{analysis.summary.riskiest_service or 'N/A'}`",
                f"- **Riskiest Host**: `{analysis.summary.riskiest_host or 'N/A'}`",
                "\n**Top Services by Incident Count**:",
            ]
            for svc, cnt in svc_counts.most_common(5):
                lines.append(f"- `{svc}`: {cnt} incident(s)")
            lines.append("\n**Top Hosts by Incident Count**:")
            for host, cnt in host_counts.most_common(5):
                lines.append(f"- `{host}`: {cnt} incident(s)")

            problems_hl = [p for p in analysis.problems if p.category == "Host-Hotspot"][:3]
            for inc in eval_pool[:3]:
                evidence_refs.append(
                    ChatEvidenceRef(
                        ref_type="incident",
                        id=inc.id,
                        label=f"{inc.service} @ {inc.host}",
                        detail=f"{inc.severity} — {inc.title}",
                    )
                )
            followups = [
                "What are the top problems in this dataset?",
                "Show all metric anomalies and threshold breaches.",
                f"Analyze {eval_pool[0].id}" if eval_pool else "Give dataset summary",
            ]
            return "\n".join(lines), problems_hl, evidence_refs, followups

        if intent == "metric_anomalies":
            lines = [
                f"### Metric Anomalies & Threshold Breaches ({analysis.dataset_name})",
            ]
            if analysis.anomalies:
                lines.append("**Detected Anomalies**:")
                for a in analysis.anomalies[:8]:
                    lines.append(f"- {a}")
            else:
                lines.append("No automatic metric threshold breaches were flagged.")

            if analysis.metric_statistics:
                lines.append("\n**Telemetry Metric Statistics**:")
                for m in analysis.metric_statistics[:8]:
                    thr = f" | threshold {m.threshold_hint}" if m.threshold_hint is not None else ""
                    lines.append(
                        f"- `{m.metric_name}`: avg **{m.avg_value}**, min {m.min_value}, max **{m.max_value}** "
                        f"({m.anomaly_count} anomaly/anomalies{thr})"
                    )
                    evidence_refs.append(
                        ChatEvidenceRef(
                            ref_type="metric",
                            id=m.metric_name,
                            label=f"{m.metric_name} (max {m.max_value})",
                            detail=f"avg {m.avg_value}, anomalies={m.anomaly_count}",
                        )
                    )

            critical_alerts = [a for a in alerts if a.severity.lower() in ("critical", "high")][:4]
            if critical_alerts:
                lines.append("\n**Top High/Critical Alerts**:")
                for alt in critical_alerts:
                    lines.append(f"- `{alt.id}` [{alt.severity}] `{alt.host}` `{alt.metric_name}` = {alt.observed_value} (threshold {alt.threshold})")
                    evidence_refs.append(
                        ChatEvidenceRef(
                            ref_type="alert",
                            id=alt.id,
                            label=f"{alt.metric_name}={alt.observed_value}",
                            detail=alt.description,
                        )
                    )

            followups = [
                "What are the top problems in this dataset?",
                "Which host is impacted the most?",
                "Give me prioritized remediation recommendations.",
            ]
            return "\n".join(lines), [], evidence_refs, followups

        if intent == "remediation":
            eval_pool = [i for i in incidents if not i.is_historical] or incidents
            crit_first = sorted(
                eval_pool,
                key=lambda x: {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}.get(x.severity, 4),
            )[:3]
            lines = [
                f"### Prioritized Remediation Plan ({analysis.dataset_name})",
                "\n**Dataset-Level Actions**:",
            ]
            for rec in analysis.recommendations:
                lines.append(f"- {rec}")

            lines.append("\n**Top Incident-Specific Actions**:")
            for inc in crit_first:
                _, _, recs, _ = DeterministicRulesEngine.analyze(inc, [], [], [])
                if recs:
                    top_r = recs[0]
                    lines.append(f"- `{inc.id}` ({inc.severity} `{inc.service}`): **{top_r.title}** — {top_r.description}")
                    evidence_refs.append(
                        ChatEvidenceRef(
                            ref_type="recommendation",
                            id=top_r.action_id,
                            label=f"{inc.id}: {top_r.title}",
                            detail=top_r.risk_level,
                        )
                    )
            followups = [
                f"Give full root-cause details for {crit_first[0].id}" if crit_first else "Give dataset summary",
                "What are the top problems in this dataset?",
            ]
            return "\n".join(lines), analysis.problems[:2], evidence_refs, followups

        if intent == "project_architecture":
            health = await self.repo.check_health()
            lines = [
                "### OpsGenie-Lite Project Architecture & Health",
                f"- **Persistence Mode**: `{health.get('mode')}` (connected={health.get('connected')})",
                f"- **Loaded Data**: {health.get('incident_count', len(incidents))} incidents, {health.get('alert_count', len(alerts))} alerts, {health.get('dataset_count', 1)} dataset(s)",
                f"- **Inference Mode**: `{settings.LLM_PROVIDER}` (deterministic rules engine active whenever no external API key is set)",
                "\n**Core FastAPI Segments**:",
                "- `GET /api/v1/health` — Live DB, LLM provider, and SMTP diagnostics",
                "- `GET/POST /api/v1/incidents` & `POST /api/v1/incidents/{id}/investigate` — Incident Explorer + 12-stage LangGraph triage",
                "- `POST /api/v1/datasets/ingest` & `GET /api/v1/datasets/{id}/analysis` — CSV/JSON/JSONL dataset ingestion & automated problem discovery",
                "- `POST /api/v1/chat` — Grounded Problem-Finder Chatbot across datasets, alerts, and investigations",
            ]
            followups = [
                "What are the top problems in the active dataset?",
                "Show me all metric anomalies.",
            ]
            return "\n".join(lines), [], [], followups

        # Default: dataset_summary
        s = analysis.summary
        problems_hl = analysis.problems[:3]
        lines = [
            f"### Dataset Analysis Summary: **{analysis.dataset_name}**",
            f"- **Health Score**: **{s.health_score}/100**",
            f"- **Records**: {s.total_incidents} total incidents ({s.active_incidents} active, {s.historical_incidents} historical) | {s.total_alerts} alerts",
            f"- **Footprint**: {s.unique_services} service(s), {s.unique_hosts} host(s), {s.unique_data_centers} data center(s)",
            f"- **Riskiest Entities**: Service `{s.riskiest_service or 'N/A'}` | Host `{s.riskiest_host or 'N/A'}`",
            f"- **Historical Resolution Coverage**: {s.resolution_coverage_pct}%",
            f"- **Severity Breakdown**: {analysis.distributions.get('severity', {})}",
            f"- **Category Breakdown**: {analysis.distributions.get('category', {})}",
        ]
        if problems_hl:
            lines.append("\n**Top Detected Problems**:")
            for p in problems_hl:
                lines.append(f"- **[{p.severity} | Impact {p.impact_score}]** {p.title}")
                evidence_refs.append(
                    ChatEvidenceRef(
                        ref_type="problem",
                        id=p.problem_id,
                        label=p.title,
                        detail=f"Impact {p.impact_score}/100",
                    )
                )

        followups = [
            "What are the top problems in this dataset?",
            "Which host and service have the most failures?",
            "Show me metric anomalies and threshold breaches.",
        ]
        return "\n".join(lines), problems_hl, evidence_refs, followups
