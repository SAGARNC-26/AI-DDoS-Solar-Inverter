
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import SecurityEvent
from app.schemas.events import SecurityEventCreate


router = APIRouter(
    prefix="/api/events",
    tags=["Security Events"]
)


@router.post("")
def create_event(
    data: SecurityEventCreate,
    db: Session = Depends(get_db)
):
    event = SecurityEvent(
        timestamp=data.timestamp,
        inverter_id=data.inverter_id,
        monitor_id=data.monitor_id,
        event_type=data.event_type,
        attack_type=data.attack_type,
        risk_level=data.risk_level,
        ddos_probability=data.ddos_probability,
        anomaly_score=data.anomaly_score,
        action=data.action,
        source_ip=data.source_ip,
        description=data.description
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return {
        "status": "created",
        "event_id": event.id,
        "monitor_id": event.monitor_id,
        "message": "Security event created successfully"
    }


@router.get("")
def get_events(
    limit: int = 100,
    db: Session = Depends(get_db)
):
    events = (
        db.query(SecurityEvent)
        .order_by(SecurityEvent.timestamp.desc())
        .limit(max(1, min(limit, 1000)))
        .all()
    )

    return [
        {
            "id": event.id,
            "timestamp": event.timestamp,
            "inverter_id": event.inverter_id,
            "monitor_id": event.monitor_id,
            "event_type": event.event_type,
            "attack_type": event.attack_type,
            "risk_level": event.risk_level,
            "ddos_probability": event.ddos_probability,
            "anomaly_score": event.anomaly_score,
            "action": event.action,
            "source_ip": event.source_ip,
            "description": event.description
        }
        for event in events
    ]
