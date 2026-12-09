from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.common import current_utc_iso, EvidenceItem, MetricReading


class IncidentBase(BaseModel):
    title: str
    description: str
    service: str
    component: str
    host: str
    rack: str
    data_center: str
    severity: str  # Critical, High, Medium, Low
    status: str = "Open"  # Open, Investigating, Mitigated, Resolved, Closed
    category: str  # Compute, Memory, Storage, Network, Application, Hardware, Thermal
    source: str
    related_alert_ids: List[str] = Field(default_factory=list)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    is_historical: bool = False
    resolution_summary: Optional[str] = None


class IncidentCreate(IncidentBase):
    id: Optional[str] = None


class Incident(IncidentBase):
    id: str
    created_at: str = Field(default_factory=current_utc_iso)
    updated_at: str = Field(default_factory=current_utc_iso)

    model_config = ConfigDict(from_attributes=True)


class IncidentFilter(BaseModel):
    severity: Optional[str] = None
    status: Optional[str] = None
    service: Optional[str] = None
    host: Optional[str] = None
    category: Optional[str] = None
    data_center: Optional[str] = None
    search: Optional[str] = None
    is_historical: Optional[bool] = False
    page: int = 1
    page_size: int = 20
