from typing import List, Dict, Any, Optional, TypedDict
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert
from app.schemas.investigation_schema import (
    DiagnosticResult,
    HistoricalMatch,
    RootCauseHypothesis,
    RemediationRecommendation,
    RiskAssessment,
    InvestigationReport,
)
from app.schemas.common import AuditEvent


class InvestigationState(TypedDict, total=False):
    # Execution Context
    investigation_id: str
    incident_id: str
    options: Dict[str, Any]
    
    # Lifecycle & Progress
    current_stage: str
    progress_percentage: int
    status: str
    
    # Loaded Domain Entities
    incident: Optional[Incident]
    raw_alerts: List[Alert]
    correlated_alerts: List[Alert]
    telemetry: Dict[str, Any]
    
    # Findings & Intelligence
    historical_matches: List[HistoricalMatch]
    diagnostic_results: List[DiagnosticResult]
    hypotheses: List[RootCauseHypothesis]
    supporting_evidence: List[Dict[str, Any]]
    contradictory_evidence: List[Dict[str, Any]]
    
    # Risk & Remediation
    risk_assessment: Optional[RiskAssessment]
    recommendations: List[RemediationRecommendation]
    executive_summary: str
    limitations: List[str]
    
    # Audit & Diagnostics Tracking
    tool_calls: List[Dict[str, Any]]
    audit_events: List[AuditEvent]
    provider_info: Dict[str, Any]
    errors: List[str]
    warnings: List[str]
    
    # Final Output
    report: Optional[InvestigationReport]
    is_persisted: bool
