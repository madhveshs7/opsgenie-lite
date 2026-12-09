from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert
from app.schemas.investigation_schema import RiskAssessment, ContributingRiskFactor
from app.core.config import settings


class RiskService:
    """
    Deterministic Operational Risk Calculation Service.
    Calculates an objective risk score from 0 to 100 using documented, configurable weights:
    - Incident Severity (0.25)
    - Correlated Alerts Count & Severity (0.20)
    - Impacted Host / Service Blast Radius (0.20)
    - Telemetry Threshold Violations (0.15)
    - Incident Duration & Escalation (0.10)
    - Dependency & Critical Service Failure (0.10)
    
    Score Boundaries:
    - 85 - 100: Critical
    - 60 - 84: High
    - 30 - 59: Medium
    - 0 - 29: Low
    """

    @classmethod
    def calculate_risk(
        cls,
        incident: Incident,
        correlated_alerts: List[Alert],
        telemetry: Optional[Dict[str, Any]] = None,
        dependencies_impacted: Optional[List[str]] = None
    ) -> RiskAssessment:
        factors: List[ContributingRiskFactor] = []
        missing_inputs: List[str] = []

        # 1. Incident Severity Component (Weight: settings.WEIGHT_SEVERITY = 0.25)
        sev_map = {"critical": 100.0, "high": 75.0, "medium": 45.0, "low": 20.0}
        raw_sev_score = sev_map.get(incident.severity.lower(), 40.0)
        factors.append(ContributingRiskFactor(
            factor="Incident Severity",
            score=raw_sev_score,
            weight=settings.WEIGHT_SEVERITY,
            weighted_score=round(raw_sev_score * settings.WEIGHT_SEVERITY, 2),
            explanation=f"Incident baseline severity classified as {incident.severity}."
        ))

        # 2. Correlated Alerts Component (Weight: settings.WEIGHT_CORRELATED_ALERTS = 0.20)
        num_alerts = len(correlated_alerts)
        if num_alerts == 0:
            raw_alert_score = 15.0
            alert_exp = "No correlated alerts detected."
        else:
            crit_count = sum(1 for a in correlated_alerts if a.severity.lower() == "critical")
            high_count = sum(1 for a in correlated_alerts if a.severity.lower() == "high")
            # Base on alert count + critical multipliers (cap at 100)
            raw_alert_score = min(100.0, (num_alerts * 12.0) + (crit_count * 25.0) + (high_count * 15.0))
            alert_exp = f"{num_alerts} correlated alert(s) identified ({crit_count} Critical, {high_count} High)."
            
        factors.append(ContributingRiskFactor(
            factor="Correlated Alerts Burden",
            score=raw_alert_score,
            weight=settings.WEIGHT_CORRELATED_ALERTS,
            weighted_score=round(raw_alert_score * settings.WEIGHT_CORRELATED_ALERTS, 2),
            explanation=alert_exp
        ))

        # 3. Blast Radius (Host, Service, DC Tier) (Weight: settings.WEIGHT_HOST_SERVICE_BLAST = 0.20)
        tier = incident.metadata.get("tier", "tier-2") if incident.metadata else "tier-2"
        tier_scores = {"tier-1": 95.0, "tier-2": 65.0, "tier-3": 35.0}
        raw_blast_score = tier_scores.get(tier.lower(), 60.0)
        if incident.service in ["payment-gateway", "postgres-primary", "edge-api-gateway", "auth-worker"]:
            raw_blast_score = min(100.0, raw_blast_score + 10.0)
            
        factors.append(ContributingRiskFactor(
            factor="Blast Radius & Service Tier",
            score=raw_blast_score,
            weight=settings.WEIGHT_HOST_SERVICE_BLAST,
            weighted_score=round(raw_blast_score * settings.WEIGHT_HOST_SERVICE_BLAST, 2),
            explanation=f"Impacted service '{incident.service}' operates on critical tier '{tier}' in host '{incident.host}'."
        ))

        # 4. Telemetry Violations (Weight: settings.WEIGHT_TELEMETRY_VIOLATION = 0.15)
        metrics_dict = telemetry or incident.metrics or {}
        if not metrics_dict:
            missing_inputs.append("Live host telemetry stream unavailable; using estimated metric violation baseline.")
            raw_telem_score = 40.0
            telem_exp = "Telemetry metrics missing or sparse."
        else:
            violations = 0
            if metrics_dict.get("cpu_utilization_pct", 0) > 90:
                violations += 1
            if metrics_dict.get("memory_used_pct", 0) > 90:
                violations += 1
            if metrics_dict.get("disk_usage_pct", 0) > 90:
                violations += 1
            if metrics_dict.get("rx_dropped_per_sec", 0) > 100:
                violations += 1
            if metrics_dict.get("p99_latency_ms", 0) > 2000:
                violations += 1
            if metrics_dict.get("inlet_temp_celsius", 0) > 35:
                violations += 1
            if metrics_dict.get("available_replicas") == 0:
                violations += 1

            raw_telem_score = min(100.0, 30.0 + (violations * 25.0))
            telem_exp = f"Detected {violations} critical telemetry threshold violation(s) in active metrics."

        factors.append(ContributingRiskFactor(
            factor="Telemetry Threshold Violations",
            score=raw_telem_score,
            weight=settings.WEIGHT_TELEMETRY_VIOLATION,
            weighted_score=round(raw_telem_score * settings.WEIGHT_TELEMETRY_VIOLATION, 2),
            explanation=telem_exp
        ))

        # 5. Incident Duration & Escalation (Weight: settings.WEIGHT_DURATION_ESCALATION = 0.10)
        try:
            created_dt = datetime.fromisoformat(incident.created_at.replace("Z", "+00:00"))
            now_dt = datetime.now(timezone.utc)
            duration_minutes = max(0, int((now_dt - created_dt).total_seconds() / 60))
            if duration_minutes > 120:
                raw_duration_score = 90.0
                dur_exp = f"Incident duration exceeding 2 hours ({duration_minutes}m) without complete resolution."
            elif duration_minutes > 30:
                raw_duration_score = 65.0
                dur_exp = f"Active incident running for {duration_minutes} minutes."
            else:
                raw_duration_score = 40.0
                dur_exp = f"Incident recently detected ({duration_minutes} minutes ago)."
        except Exception:
            missing_inputs.append("Timestamp parsing exception; using default duration score.")
            raw_duration_score = 50.0
            dur_exp = "Duration calculated from approximate window."

        factors.append(ContributingRiskFactor(
            factor="Incident Duration & Escalation",
            score=raw_duration_score,
            weight=settings.WEIGHT_DURATION_ESCALATION,
            weighted_score=round(raw_duration_score * settings.WEIGHT_DURATION_ESCALATION, 2),
            explanation=dur_exp
        ))

        # 6. Dependency Failures (Weight: settings.WEIGHT_DEPENDENCY_FAILURE = 0.10)
        dep_count = len(dependencies_impacted) if dependencies_impacted else 0
        if dep_count > 0:
            raw_dep_score = min(100.0, 50.0 + (dep_count * 25.0))
            dep_exp = f"{dep_count} downstream / upstream service dependency disruptions detected."
        else:
            raw_dep_score = 25.0
            dep_exp = "No cascading service dependency outages detected."

        factors.append(ContributingRiskFactor(
            factor="Cascading Dependency Failure",
            score=raw_dep_score,
            weight=settings.WEIGHT_DEPENDENCY_FAILURE,
            weighted_score=round(raw_dep_score * settings.WEIGHT_DEPENDENCY_FAILURE, 2),
            explanation=dep_exp
        ))

        # Aggregate weighted score
        final_score = int(round(sum(f.weighted_score for f in factors)))
        final_score = max(0, min(100, final_score))

        # Determine Category
        if final_score >= 85:
            category = "Critical"
        elif final_score >= 60:
            category = "High"
        elif final_score >= 30:
            category = "Medium"
        else:
            category = "Low"

        explanation = (
            f"Calculated operational risk score of {final_score}/100 ({category}). "
            f"Primary contributors: {factors[0].explanation} {factors[1].explanation}"
        )

        return RiskAssessment(
            score=final_score,
            category=category,
            contributing_factors=factors,
            explanation=explanation,
            missing_inputs=missing_inputs
        )
