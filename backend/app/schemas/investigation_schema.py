from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.schemas.common import current_utc_iso, AuditEvent
from app.schemas.alert_schema import Alert


class InvestigationRequest(BaseModel):
    force_refresh: bool = False
    llm_provider: Optional[str] = None
    include_historical: bool = True
    include_diagnostics: bool = True


class InvestigationStartResponse(BaseModel):
    investigation_id: str
    incident_id: str
    status: str
    status_url: str
    result_url: str
    message: str


class DiagnosticResult(BaseModel):
    tool_name: str
    status: str  # "success", "error", "unavailable"
    observations: str
    evidence_ids: List[str] = Field(default_factory=list)
    relevant_metrics: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=current_utc_iso)
    errors: Optional[str] = None


class RootCauseHypothesis(BaseModel):
    hypothesis_id: str
    cause: str
    confidence: float  # 0.0 to 1.0 (confidence represents uncertainty, not a guarantee)
    explanation: str
    supporting_evidence: List[str] = Field(default_factory=list)
    contradictory_evidence: List[str] = Field(default_factory=list)


class RemediationRecommendation(BaseModel):
    action_id: str
    title: str
    description: str
    rationale: str
    risk_level: str  # "Low", "Medium", "High"
    expected_outcome: str
    approval_required: bool
    status: str = "recommended"  # "recommended", "approved", "rejected", "executed"


class ContributingRiskFactor(BaseModel):
    factor: str
    score: float
    weight: float
    weighted_score: float
    explanation: str


class RiskAssessment(BaseModel):
    score: int  # 0 to 100
    category: str  # "Low", "Medium", "High", "Critical"
    contributing_factors: List[ContributingRiskFactor] = Field(default_factory=list)
    explanation: str
    missing_inputs: List[str] = Field(default_factory=list)


class HistoricalMatch(BaseModel):
    incident_id: str
    title: str
    similarity_score: float
    matched_fields: List[str] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    resolution_summary: Optional[str] = None


class InvestigationReport(BaseModel):
    investigation_id: str
    incident_id: str
    status: str
    created_at: str
    completed_at: str
    executive_summary: str
    classification: Dict[str, Any]
    risk_assessment: RiskAssessment
    correlated_alerts: List[Alert] = Field(default_factory=list)
    hypotheses: List[RootCauseHypothesis] = Field(default_factory=list)
    supporting_evidence: List[Dict[str, Any]] = Field(default_factory=list)
    contradictory_evidence: List[Dict[str, Any]] = Field(default_factory=list)
    historical_matches: List[HistoricalMatch] = Field(default_factory=list)
    diagnostic_results: List[DiagnosticResult] = Field(default_factory=list)
    recommendations: List[RemediationRecommendation] = Field(default_factory=list)
    limitations_and_missing_data: List[str] = Field(default_factory=list)
    audit_references: List[AuditEvent] = Field(default_factory=list)
    provider_info: Dict[str, Any] = Field(default_factory=dict)


class InvestigationStatusResponse(BaseModel):
    investigation_id: str
    incident_id: str
    status: str  # "queued", "running", "awaiting_approval", "completed", "failed", "cancelled"
    current_stage: str
    progress_percentage: int
    created_at: str
    started_at: Optional[str] = None
    updated_at: str
    completed_at: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    report_available: bool = False
    report: Optional[InvestigationReport] = None


class ActionApprovalRequest(BaseModel):
    approved: bool
    approver: str = "NOC-Operator"
    notes: Optional[str] = None
