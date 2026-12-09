from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.common import current_utc_iso


class AlertBase(BaseModel):
    source_system: str
    metric_name: str
    host: str
    component: str
    observed_value: float
    threshold: float
    severity: str  # Critical, High, Medium, Low
    description: str
    correlation_id: Optional[str] = None
    incident_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AlertCreate(AlertBase):
    id: Optional[str] = None
    timestamp: Optional[str] = None


class Alert(AlertBase):
    id: str
    timestamp: str = Field(default_factory=current_utc_iso)

    model_config = ConfigDict(from_attributes=True)
