from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from app.schemas.common import current_utc_iso


class DatasetRecord(BaseModel):
    dataset_id: str
    name: str
    description: str = ""
    source_type: Literal["seed", "csv", "json", "jsonl", "sample"] = "json"
    created_at: str = Field(default_factory=current_utc_iso)
    incident_count: int = 0
    alert_count: int = 0
    active_incident_count: int = 0
    historical_incident_count: int = 0
    incident_ids: List[str] = Field(default_factory=list)
    alert_ids: List[str] = Field(default_factory=list)
    columns_detected: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    is_active_pool: bool = True


class DatasetIngestRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = ""
    format: Literal["json", "csv", "jsonl"] = "json"
    raw_content: Optional[str] = None
    records: Optional[List[Dict[str, Any]]] = None
    alerts: Optional[List[Dict[str, Any]]] = None
    mode: Literal["merge", "replace"] = "merge"
    tags: List[str] = Field(default_factory=list)


class DatasetProblem(BaseModel):
    problem_id: str
    title: str
    severity: Literal["Critical", "High", "Medium", "Low"]
    category: str
    impact_score: int  # 0 to 100
    affected_count: int
    affected_incident_ids: List[str] = Field(default_factory=list)
    affected_services: List[str] = Field(default_factory=list)
    affected_hosts: List[str] = Field(default_factory=list)
    evidence: List[str] = Field(default_factory=list)
    root_cause_pattern: str
    recommended_action: str


class MetricSummary(BaseModel):
    metric_name: str
    count: int
    min_value: float
    max_value: float
    avg_value: float
    anomaly_count: int = 0
    threshold_hint: Optional[float] = None


class DatasetAnalysisSummary(BaseModel):
    total_incidents: int
    active_incidents: int
    historical_incidents: int
    total_alerts: int
    unique_hosts: int
    unique_services: int
    unique_data_centers: int
    health_score: int  # 0 to 100 (higher = healthier)
    riskiest_service: Optional[str] = None
    riskiest_host: Optional[str] = None
    resolution_coverage_pct: float = 0.0


class DatasetAnalysisReport(BaseModel):
    dataset_id: str
    dataset_name: str
    analyzed_at: str = Field(default_factory=current_utc_iso)
    summary: DatasetAnalysisSummary
    distributions: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    metric_statistics: List[MetricSummary] = Field(default_factory=list)
    problems: List[DatasetProblem] = Field(default_factory=list)
    anomalies: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class SampleDatasetInfo(BaseModel):
    sample_id: str
    name: str
    description: str
    incident_count: int
    alert_count: int
    focus_areas: List[str] = Field(default_factory=list)
