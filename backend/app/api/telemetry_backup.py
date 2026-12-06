
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Telemetry, SecurityEvent
from app.schemas.telemetry import TelemetryData
from app.services.ml_service import ml_service

router = APIRouter(
    prefix="/api/telemetry",
    tags=["Telemetry"],
)


@router.post("")
def receive_telemetry(
    data: TelemetryData,
    db: Session = Depends(get_db),
):
    telemetry = Telemetry(
        timestamp=data.timestamp,
        inverter_id=data.inverter_id,
        monitor_id=data.monitor_id,
        pps=data.pps,
        bps=data.bps,
        unique_source_ips=data.unique_source_ips,
        avg_packet_size=data.avg_packet_size,
        ip_entropy=data.ip_entropy,
        max_requests_per_ip=data.max_requests_per_ip,
        pv_voltage=data.pv_voltage,
        pv_current=data.pv_current,
        frequency=data.frequency,
        thd=data.thd,
    )

    db.add(telemetry)
    db.commit()
    db.refresh(telemetry)

    required_ml_values = (
        data.max_requests_per_ip,
        data.pv_voltage,
        data.pv_current,
        data.frequency,
        data.thd,
    )

    if any(value is None for value in required_ml_values):
        return {
            "status": "received",
            "id": telemetry.id,
            "inverter_id": telemetry.inverter_id,
            "monitor_id": telemetry.monitor_id,
            "timestamp": telemetry.timestamp,
            "ml_status": "skipped",
            "message": (
                "Telemetry stored; ML prediction skipped "
                "because required ML inputs are missing."
            ),
        }

    try:
        prediction = ml_service.predict(data)
    except Exception as exc:
        return {
            "status": "received",
            "id": telemetry.id,
            "inverter_id": telemetry.inverter_id,
            "monitor_id": telemetry.monitor_id,
            "timestamp": telemetry.timestamp,
            "ml_status": "error",
            "message": f"Telemetry stored; ML inference failed: {exc}",
        }

    event = SecurityEvent(
        timestamp=data.timestamp,
        inverter_id=data.inverter_id,
        event_type="ML_ASSESSMENT",
        attack_type=(
            "DDoS" if prediction["network_risk"] >= 0.5 else None
        ),
        risk_level=prediction["risk_level"],
        ddos_probability=prediction["network_risk"],
        anomaly_score=prediction["sensor_risk"],
        action="MONITOR",
        description=(
            f"Monitor: {data.monitor_id}; "
            f"Combined risk: {prediction['final_risk']:.3f}; "
            f"network risk: {prediction['network_risk']:.3f}; "
            f"sensor risk: {prediction['sensor_risk']:.3f}"
        ),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return {
        "status": "received",
        "id": telemetry.id,
        "inverter_id": telemetry.inverter_id,
        "monitor_id": telemetry.monitor_id,
        "timestamp": telemetry.timestamp,
        "ml_status": "success",
        "prediction": prediction,
        "event_id": event.id,
    }


@router.get("")
def get_telemetry(
    limit: int = 100,
    db: Session = Depends(get_db),
):
    records = (
        db.query(Telemetry)
        .order_by(Telemetry.timestamp.desc())
        .limit(max(1, min(limit, 1000)))
        .all()
    )

    return [
        {
            "id": record.id,
            "timestamp": record.timestamp,
            "inverter_id": record.inverter_id,
            "monitor_id": record.monitor_id,
            "pps": record.pps,
            "bps": record.bps,
            "unique_source_ips": record.unique_source_ips,
            "avg_packet_size": record.avg_packet_size,
            "ip_entropy": record.ip_entropy,
            "max_requests_per_ip": record.max_requests_per_ip,
            "pv_voltage": record.pv_voltage,
            "pv_current": record.pv_current,
            "frequency": record.frequency,
            "thd": record.thd,
        }
        for record in records
    ]
