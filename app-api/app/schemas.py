from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# Health
class HealthResponse(BaseModel):
    ok: bool
    timestamp: datetime


# Alerts
class AlertResponse(BaseModel):
    alert_id: str
    event_id: str
    rule_id: str
    score: Optional[float] = Field(None, ge=0, le=1)
    severity: str
    created_at: datetime
    payload: Dict[str, Any]
    status: str

    class Config:
        from_attributes = True


class AlertListResponse(BaseModel):
    alerts: List[AlertResponse]
    total: int
    limit: int
    offset: int


class AlertDecideRequest(BaseModel):
    decision: str = Field(..., pattern="^(approve|deny|false_positive)$")
    notes: Optional[str] = None


# Rules
class RuleResponse(BaseModel):
    rule_id: str
    version: int
    name: str
    dsl: Dict[str, Any]
    enabled: bool
    created_at: datetime
    activated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RuleCreateRequest(BaseModel):
    rule_id: str
    name: str
    dsl: Dict[str, Any]


# Metrics
class MetricResponse(BaseModel):
    ts: datetime
    metric: str
    value: float
    labels: Dict[str, Any] = {}

    class Config:
        from_attributes = True



