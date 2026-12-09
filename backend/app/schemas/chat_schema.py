from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from app.schemas.common import current_utc_iso
from app.schemas.dataset_schema import DatasetProblem


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None
    dataset_id: Optional[str] = None
    incident_id: Optional[str] = None
    llm_provider: Optional[str] = None


class ChatEvidenceRef(BaseModel):
    ref_type: Literal["incident", "alert", "problem", "metric", "recommendation"]
    id: str
    label: str
    detail: str = ""


class ChatMessageResponse(BaseModel):
    session_id: str
    reply: str
    intent: str
    dataset_id: Optional[str] = None
    incident_id: Optional[str] = None
    problems_highlighted: List[DatasetProblem] = Field(default_factory=list)
    evidence_refs: List[ChatEvidenceRef] = Field(default_factory=list)
    suggested_followups: List[str] = Field(default_factory=list)
    provider_info: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=current_utc_iso)


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    timestamp: str = Field(default_factory=current_utc_iso)
    intent: Optional[str] = None
    evidence_refs: List[ChatEvidenceRef] = Field(default_factory=list)
    problems_highlighted: List[DatasetProblem] = Field(default_factory=list)


class ChatSessionHistory(BaseModel):
    session_id: str
    dataset_id: Optional[str] = None
    incident_id: Optional[str] = None
    messages: List[ChatTurn] = Field(default_factory=list)
    created_at: str = Field(default_factory=current_utc_iso)
    updated_at: str = Field(default_factory=current_utc_iso)
