from fastapi import FastAPI, HTTPException, Query, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import os
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, text, Text

from app.database import get_db
from app.models import Alert, Rule, Case, Metric, AlertStatus, AlertSeverity
from app.schemas import (
    AlertResponse,
    AlertListResponse,
    AlertDecideRequest,
    RuleResponse,
    RuleCreateRequest,
    MetricResponse,
    HealthResponse,
)

app = FastAPI(
    title="Fraud Detection API",
    description="Real-time fraud detection API with rules engine and drift monitoring",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security (simple JWT for demo)
security = HTTPBearer(auto_error=False)


# Mock authentication (for demo purposes)
async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    # In production, validate JWT token here
    if credentials:
        return {"user_id": "demo_user", "role": "analyst"}
    return {"user_id": "anonymous", "role": "viewer"}


# Health endpoint
@app.get("/health")
async def health(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Check database connection
        db.execute(text("SELECT 1"))
        return {"ok": True, "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database connection failed: {str(e)}")


# Alerts endpoints
@app.get("/api/alerts")
async def list_alerts(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """List alerts with pagination"""
    try:
        # Build query
        query = db.query(Alert)
        
        # Filter by status if provided
        if status:
            # Convert status to lowercase to match database enum values
            status_lower = status.lower()
            # Validate status value
            valid_statuses = ['open', 'approved', 'denied', 'false_positive', 'closed']
            if status_lower not in valid_statuses:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}. Valid values: {', '.join(valid_statuses)}")
            # Use text() to compare with string literal since database enum uses lowercase
            # SQLAlchemy ENUM converts to uppercase, so we need to cast the column to text
            query = query.filter(func.cast(Alert.status, Text) == status_lower)
        
        # Get total count
        total = query.count()
        
        # Get alerts with pagination - use raw SQL to get enum values as text
        alerts_query = text("""
            SELECT 
                alert_id,
                event_id,
                rule_id,
                score,
                CAST(severity AS TEXT) as severity,
                CAST(status AS TEXT) as status,
                created_at,
                payload
            FROM alerts
            WHERE (:status_filter IS NULL OR CAST(status AS TEXT) = :status_filter)
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """)
        
        result = db.execute(
            alerts_query,
            {
                "status_filter": status.lower() if status else None,
                "limit": limit,
                "offset": offset
            }
        )
        
        # Get total count
        count_query = text("""
            SELECT COUNT(*) 
            FROM alerts
            WHERE (:status_filter IS NULL OR CAST(status AS TEXT) = :status_filter)
        """)
        total = db.execute(count_query, {"status_filter": status.lower() if status else None}).scalar()
        
        # Convert to response format
        alert_responses = []
        for row in result:
            alert_responses.append(
                AlertResponse(
                    alert_id=str(row.alert_id),
                    event_id=row.event_id,
                    rule_id=row.rule_id,
                    score=float(row.score) if row.score else 0.0,
                    severity=row.severity.lower(),
                    created_at=row.created_at,
                    payload=row.payload,
                    status=row.status.lower(),
                )
            )
        
        return AlertListResponse(
            alerts=alert_responses,
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/alerts/{alert_id}")
async def get_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Get alert by ID"""
    try:
        alert = db.query(Alert).filter(Alert.alert_id == uuid.UUID(alert_id)).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return AlertResponse(
            alert_id=str(alert.alert_id),
            event_id=alert.event_id,
            rule_id=alert.rule_id,
            score=float(alert.score) if alert.score else 0.0,
            severity=alert.severity.value,
            created_at=alert.created_at,
            payload=alert.payload,
            status=alert.status.value,
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid alert ID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/alerts/{alert_id}/decide")
async def decide_alert(
    alert_id: str,
    request: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Adjudicate an alert (approve/deny/false_positive)"""
    try:
        # Get alert
        alert = db.query(Alert).filter(Alert.alert_id == uuid.UUID(alert_id)).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        decision = request.get("decision")
        notes = request.get("notes")
        
        # Map decision to status
        decision_map = {
            "approve": AlertStatus.APPROVED,
            "deny": AlertStatus.DENIED,
            "false_positive": AlertStatus.FALSE_POSITIVE,
        }
        
        if decision not in decision_map:
            raise HTTPException(status_code=400, detail=f"Invalid decision: {decision}")
        
        # Update alert status
        alert.status = decision_map[decision]
        alert.updated_at = datetime.utcnow()
        
        # Create case record
        case = Case(
            alert_id=alert.alert_id,
            decision=decision,  # Store as text (approve/deny/false_positive)
            notes=notes,
            assignee=user.get("user_id", "unknown"),
        )
        db.add(case)
        db.commit()
        db.refresh(alert)
        
        return {
            "alert_id": str(alert.alert_id),
            "decision": decision,
            "notes": notes,
            "updated_at": alert.updated_at.isoformat(),
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid alert ID format")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Rules endpoints
@app.get("/api/rules")
async def list_rules(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """List all rules with active versions"""
    try:
        # Get all rules, grouped by rule_id, showing latest activated version
        rules = db.query(Rule).filter(
            and_(Rule.enabled == True, Rule.activated_at.isnot(None))
        ).order_by(Rule.rule_id, desc(Rule.activated_at)).all()
        
        # Group by rule_id and get latest activated version
        rules_dict = {}
        for rule in rules:
            if rule.rule_id not in rules_dict:
                rules_dict[rule.rule_id] = rule
        
        rule_responses = [
            RuleResponse(
                rule_id=rule.rule_id,
                version=rule.version,
                name=rule.name,
                dsl=rule.dsl,
                enabled=rule.enabled,
                created_at=rule.created_at,
                activated_at=rule.activated_at,
            )
            for rule in rules_dict.values()
        ]
        
        return rule_responses
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/rules")
async def create_rule(
    request: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Create a new rule version"""
    try:
        rule_id = request.get("rule_id")
        name = request.get("name")
        dsl = request.get("dsl")
        
        if not rule_id or not name or not dsl:
            raise HTTPException(status_code=400, detail="Missing required fields: rule_id, name, dsl")
        
        # Get latest version for this rule
        latest_rule = db.query(Rule).filter(Rule.rule_id == rule_id).order_by(desc(Rule.version)).first()
        new_version = (latest_rule.version + 1) if latest_rule else 1
        
        # Create new rule version
        rule = Rule(
            rule_id=rule_id,
            version=new_version,
            name=name,
            dsl=dsl,
            enabled=True,
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        return RuleResponse(
            rule_id=rule.rule_id,
            version=rule.version,
            name=rule.name,
            dsl=rule.dsl,
            enabled=rule.enabled,
            created_at=rule.created_at,
            activated_at=rule.activated_at,
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/rules/{rule_id}/activate")
async def activate_rule(
    rule_id: str,
    version: int = Query(..., description="Version to activate"),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Activate a specific rule version"""
    try:
        # Get the rule
        rule = db.query(Rule).filter(
            and_(Rule.rule_id == rule_id, Rule.version == version)
        ).first()
        
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        
        # Activate this version
        rule.activated_at = datetime.utcnow()
        rule.enabled = True
        db.commit()
        db.refresh(rule)
        
        return {
            "rule_id": rule.rule_id,
            "version": rule.version,
            "activated_at": rule.activated_at.isoformat(),
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Metrics endpoints
@app.get("/api/metrics")
async def get_metrics(
    metric: str = Query(..., description="Metric name"),
    range: str = Query("1h", description="Time range (e.g., 1h, 24h, 7d)"),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Get time-series metrics"""
    try:
        # Parse range
        range_map = {
            "1h": timedelta(hours=1),
            "24h": timedelta(hours=24),
            "7d": timedelta(days=7),
        }
        time_range = range_map.get(range, timedelta(hours=1))
        start_time = datetime.utcnow() - time_range
        
        # Query metrics
        metrics = db.query(Metric).filter(
            and_(
                Metric.metric == metric,
                Metric.ts >= start_time,
            )
        ).order_by(Metric.ts).all()
        
        metric_responses = [
            MetricResponse(
                ts=metric.ts,
                metric=metric.metric,
                value=float(metric.value),
                labels=metric.labels or {},
            )
            for metric in metrics
        ]
        
        return metric_responses
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Drift endpoints
@app.get("/api/drift")
async def get_drift_metrics(
    feature: Optional[str] = Query(None, description="Filter by feature name"),
    range: str = Query("24h", description="Time range (e.g., 1h, 24h, 7d)"),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Get drift metrics (PSI/KS) for features"""
    try:
        # Parse range
        range_map = {
            "1h": timedelta(hours=1),
            "24h": timedelta(hours=24),
            "7d": timedelta(days=7),
        }
        time_range = range_map.get(range, timedelta(hours=24))
        start_time = datetime.utcnow() - time_range
        
        # Query PSI and KS metrics
        psi_metrics = db.query(Metric).filter(
            and_(
                Metric.metric.like("psi_%"),
                Metric.ts >= start_time,
            )
        ).order_by(Metric.ts.desc()).all()
        
        ks_metrics = db.query(Metric).filter(
            and_(
                Metric.metric.like("ks_%"),
                Metric.ts >= start_time,
            )
        ).order_by(Metric.ts.desc()).all()
        
        # Group by feature
        features_dict = {}
        
        for metric in psi_metrics:
            feature_name = metric.metric.replace("psi_", "")
            if feature and feature_name != feature:
                continue
            
            if feature_name not in features_dict:
                features_dict[feature_name] = {
                    "feature": feature_name,
                    "psi": [],
                    "ks": [],
                    "latest_psi": None,
                    "latest_ks": None,
                    "latest_psi_status": "GREEN",
                    "latest_ks_status": "GREEN",
                }
            
            labels = metric.labels or {}
            features_dict[feature_name]["psi"].append({
                "ts": metric.ts.isoformat(),
                "value": float(metric.value),
                "status": labels.get("status", "GREEN"),
            })
            
            # Get latest (compare timestamps as datetime objects)
            latest_psi_ts = None
            if features_dict[feature_name]["latest_psi"]:
                latest_psi_ts = datetime.fromisoformat(features_dict[feature_name]["latest_psi"]["ts"].replace("Z", "+00:00"))
            
            if not latest_psi_ts or metric.ts > latest_psi_ts:
                features_dict[feature_name]["latest_psi"] = {
                    "ts": metric.ts.isoformat(),
                    "value": float(metric.value),
                    "status": labels.get("status", "GREEN"),
                }
                features_dict[feature_name]["latest_psi_status"] = labels.get("status", "GREEN")
        
        for metric in ks_metrics:
            feature_name = metric.metric.replace("ks_", "")
            if feature and feature_name != feature:
                continue
            
            if feature_name not in features_dict:
                features_dict[feature_name] = {
                    "feature": feature_name,
                    "psi": [],
                    "ks": [],
                    "latest_psi": None,
                    "latest_ks": None,
                    "latest_psi_status": "GREEN",
                    "latest_ks_status": "GREEN",
                }
            
            labels = metric.labels or {}
            features_dict[feature_name]["ks"].append({
                "ts": metric.ts.isoformat(),
                "value": float(metric.value),
                "status": labels.get("status", "GREEN"),
            })
            
            # Get latest (compare timestamps as datetime objects)
            latest_ks_ts = None
            if features_dict[feature_name]["latest_ks"]:
                latest_ks_ts = datetime.fromisoformat(features_dict[feature_name]["latest_ks"]["ts"].replace("Z", "+00:00"))
            
            if not latest_ks_ts or metric.ts > latest_ks_ts:
                features_dict[feature_name]["latest_ks"] = {
                    "ts": metric.ts.isoformat(),
                    "value": float(metric.value),
                    "status": labels.get("status", "GREEN"),
                }
                features_dict[feature_name]["latest_ks_status"] = labels.get("status", "GREEN")
        
        # Convert to list and sort by feature name
        result = list(features_dict.values())
        result.sort(key=lambda x: x["feature"])
        
        return {"features": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Replay endpoint
@app.post("/api/replay")
async def trigger_replay(
    from_time: datetime = Query(..., alias="from"),
    to_time: datetime = Query(..., alias="to"),
    speed: int = Query(10, ge=1, le=100),
    filters: Optional[dict] = None,
    user=Depends(get_current_user),
):
    """Trigger incident replay (async job)"""
    import subprocess
    import json
    
    job_id = str(uuid.uuid4())
    
    # Build replay command
    # For now, we'll use alerts payload as source (since Parquet might not be available)
    # In production, this would trigger a background job that reads from Parquet
    
    # Return job info (actual replay would run in background)
    return {
        "job_id": job_id,
        "status": "accepted",
        "from": from_time.isoformat() if isinstance(from_time, datetime) else from_time,
        "to": to_time.isoformat() if isinstance(to_time, datetime) else to_time,
        "speed": speed,
        "filters": filters or {},
        "created_at": datetime.utcnow().isoformat(),
        "message": "Replay job accepted. Use replay CLI tool for actual execution: python tools/replay_incident.py --from <from> --to <to> --speed <speed>",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

