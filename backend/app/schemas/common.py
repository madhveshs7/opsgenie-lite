from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone


def current_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MetricReading(BaseModel):
    name: str
    value: float
    unit: str
    timestamp: str = Field(default_factory=current_utc_iso)
    threshold: Optional[float] = None
    is_violation: bool = False


class EvidenceItem(BaseModel):
    id: str
    source: str
    description: str
    timestamp: str = Field(default_factory=current_utc_iso)
    metric_value: Optional[float] = None
    metric_name: Optional[str] = None
    severity: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None


class AuditEvent(BaseModel):
    event_id: str
    timestamp: str = Field(default_factory=current_utc_iso)
    event_type: str
    actor: str = "OpsGenie-Agent"
    details: Dict[str, Any] = Field(default_factory=dict)
