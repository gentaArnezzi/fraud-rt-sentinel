from sqlalchemy import Column, String, Integer, Boolean, DateTime, Numeric, Text, ForeignKey, JSON, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, ENUM
from sqlalchemy.sql import func, text
import uuid
from app.database import Base
import enum


class AlertSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, enum.Enum):
    OPEN = "open"
    APPROVED = "approved"
    DENIED = "denied"
    FALSE_POSITIVE = "false_positive"
    CLOSED = "closed"


class CaseDecision(str, enum.Enum):
    APPROVE = "approve"
    DENY = "deny"
    FALSE_POSITIVE = "false_positive"


class Alert(Base):
    __tablename__ = "alerts"

    alert_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(Text, unique=True, nullable=False)
    rule_id = Column(Text, nullable=False)
    score = Column(Numeric(5, 4))
    severity = Column(ENUM(AlertSeverity), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    payload = Column(JSONB, nullable=False)
    status = Column(ENUM(AlertStatus), default=AlertStatus.OPEN)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Rule(Base):
    __tablename__ = "rules"

    rule_id = Column(Text, primary_key=True)
    version = Column(Integer, primary_key=True)
    name = Column(Text, nullable=False)
    dsl = Column(JSONB, nullable=False)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    activated_at = Column(DateTime(timezone=True))


class Case(Base):
    __tablename__ = "cases"

    case_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.alert_id"), nullable=False)
    assignee = Column(Text)
    decision = Column(Text)  # Store as text, will map to CaseDecision enum in API
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Metric(Base):
    __tablename__ = "metrics_tx"
    __table_args__ = (
        PrimaryKeyConstraint('ts', 'metric'),
    )

    ts = Column(DateTime(timezone=True), nullable=False)
    metric = Column(Text, nullable=False)
    value = Column(Numeric, nullable=False)
    labels = Column(JSONB, default={})

