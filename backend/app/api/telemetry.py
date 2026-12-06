"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from app.database.database import get_db
from app.database.models import Telemetry, SecurityEvent
from app.schemas.telemetry import TelemetryData
from app.services.ml_service import ml_service
from app.services.mitigation_service import get_mitigation_response
from app.services.ip_block_service import (
    block_ip,
    get_active_block,
    record_blocked_attempt,
)
router = APIRouter(
    prefix="/api/telemetry",
    tags=["Telemetry"],
)


@router.post("")
def receive_telemetry(
    data: TelemetryData,
    db: Session = Depends(get_db),
):
    # 1. Store incoming telemetry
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

    # 2. Check required ML inputs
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

    # 3. Run ML prediction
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

    # 4. Generate mitigation response from risk level
    mitigation = get_mitigation_response(
        prediction["risk_level"]
    )
    # 5. Simulated IP blocking
blocked_ips = []
block_duration = 60

source_ip_counts = data.source_ip_counts or {}

# Use top IPs, or derive them from source_ip_counts
candidate_ips = data.top_source_ips

if not candidate_ips and source_ip_counts:
    candidate_ips = [
        {"ip": ip, "requests": count}
        for ip, count in sorted(
            source_ip_counts.items(),
            key=lambda item: item[1],
            reverse=True
        )[:10]
    ]

# Track IPs that are already blocked and are reported again
if prediction["risk_level"] != "HIGH":

    for item in candidate_ips:
        ip = item.ip if hasattr(item, "ip") else item["ip"]
        requests_count = (
            item.requests
            if hasattr(item, "requests")
            else item.get("requests", 1)
        )

        existing_block = get_active_block(
            db,
            ip,
            data.monitor_id
        )

        if existing_block:
            updated_block = record_blocked_attempt(
                db,
                ip,
                data.monitor_id,
                requests_count
            )

            if updated_block:
                blocked_ips.append({
                    "ip_address": ip,
                    "status": "BLOCKED",
                    "attempts": updated_block.attempts_during_block,
                    "remaining_seconds": max(
                        0,
                        int(
                            (
                                updated_block.blocked_until
                                - datetime.utcnow()
                            ).total_seconds()
                        )
                    ),
                })

# If HIGH risk, temporarily block the top contributing IPs
if prediction["risk_level"] == "HIGH":

    for item in candidate_ips[:10]:
        ip = item.ip if hasattr(item, "ip") else item["ip"]
        requests_count = (
            item.requests
            if hasattr(item, "requests")
            else item.get("requests", 1)
        )

        block, block_action = block_ip(
            db=db,
            ip_address=ip,
            monitor_id=data.monitor_id,
            inverter_id=data.inverter_id,
            reason="HIGH risk DDoS traffic detected",
            risk_score=prediction["final_risk"],
            duration_seconds=block_duration,
            attempts=requests_count,
        )

        blocked_ips.append({
            "ip_address": ip,
            "status": block.status,
            "action": block_action,
            "attempts": block.attempts_during_block,
            "remaining_seconds": max(
                0,
                int(
                    (
                        block.blocked_until
                        - datetime.utcnow()
                    ).total_seconds()
                )
            ),
        })

    # 5. Store security event with selected response
    event = SecurityEvent(
        timestamp=data.timestamp,
        inverter_id=data.inverter_id,
        monitor_id=data.monitor_id,
        event_type="ML_ASSESSMENT",
        attack_type=(
            "DDoS" if prediction["network_risk"] >= 0.5 else None
        ),
        risk_level=prediction["risk_level"],
        ddos_probability=prediction["network_risk"],
        anomaly_score=prediction["sensor_risk"],
        action=mitigation["action"],
        description=(
            f"Monitor: {data.monitor_id}; "
            f"Combined risk: {prediction['final_risk']:.3f}; "
            f"network risk: {prediction['network_risk']:.3f}; "
            f"sensor risk: {prediction['sensor_risk']:.3f}; "
            f"Response: {mitigation['message']}"
        ),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    # 6. Return prediction and mitigation response
    return {
        "status": "received",
        "id": telemetry.id,
        "inverter_id": telemetry.inverter_id,
        "monitor_id": telemetry.monitor_id,
        "timestamp": telemetry.timestamp,
        "ml_status": "success",
        "prediction": prediction,
        "mitigation": mitigation,
        "event_id": event.id,
        "blocked_ips": blocked_ips,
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
    """
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Telemetry, SecurityEvent
from app.schemas.telemetry import TelemetryData
from app.services.ml_service import ml_service
from app.services.mitigation_service import get_mitigation_response
from app.services.ip_block_service import (
    block_ip,
    get_active_block,
    record_blocked_attempt,
)

router = APIRouter(
    prefix="/api/telemetry",
    tags=["Telemetry"],
)


@router.post("")
def receive_telemetry(
    data: TelemetryData,
    db: Session = Depends(get_db),
):

    # 1. Store incoming telemetry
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

    # 2. Check required ML inputs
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

    # 3. Run ML prediction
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
            "message": (
                f"Telemetry stored; ML inference failed: {exc}"
            ),
        }

    # 4. Generate mitigation response
    mitigation = get_mitigation_response(
        prediction["risk_level"]
    )

    # 5. Prepare source IP information
    blocked_ips = []
    block_duration = 60

    candidate_ips = data.top_source_ips or []

    # If top_source_ips is empty, use source_ip_counts
    if not candidate_ips and data.source_ip_counts:

        candidate_ips = [
            {
                "ip": ip,
                "requests": count,
            }
            for ip, count in sorted(
                data.source_ip_counts.items(),
                key=lambda item: item[1],
                reverse=True,
            )[:10]
        ]

    # 6. Check for existing active blocks
    # Any reported traffic from an already-blocked IP
    # is recorded as a simulated blocked attempt.

    for item in candidate_ips:

        ip = (
            item.ip
            if hasattr(item, "ip")
            else item["ip"]
        )

        requests_count = (
            item.requests
            if hasattr(item, "requests")
            else item.get("requests", 1)
        )

        existing_block = get_active_block(
            db,
            ip,
            data.monitor_id,
        )

        if existing_block:

            updated_block = record_blocked_attempt(
                db,
                ip,
                data.monitor_id,
                requests_count,
            )

            if updated_block:

                blocked_ips.append({
                    "ip_address": ip,
                    "status": "BLOCKED",
                    "action": "REJECTED_SIMULATED",
                    "attempts": (
                        updated_block.attempts_during_block
                    ),
                    "remaining_seconds": max(
                        0,
                        int(
                            (
                                updated_block.blocked_until
                                - datetime.utcnow()
                            ).total_seconds()
                        ),
                    ),
                })

    # 7. If HIGH risk, block the top contributing IPs
    if prediction["risk_level"] == "HIGH":

        for item in candidate_ips[:10]:

            ip = (
                item.ip
                if hasattr(item, "ip")
                else item["ip"]
            )

            requests_count = (
                item.requests
                if hasattr(item, "requests")
                else item.get("requests", 1)
            )

            block, block_action = block_ip(
                db=db,
                ip_address=ip,
                monitor_id=data.monitor_id,
                inverter_id=data.inverter_id,
                reason="HIGH risk DDoS traffic detected",
                risk_score=prediction["final_risk"],
                duration_seconds=block_duration,
                attempts=requests_count,
            )

            blocked_ips.append({
                "ip_address": ip,
                "status": block.status,
                "action": block_action,
                "attempts": block.attempts_during_block,
                "remaining_seconds": max(
                    0,
                    int(
                        (
                            block.blocked_until
                            - datetime.utcnow()
                        ).total_seconds()
                    ),
                ),
            })

    # 8. Store security event
    event = SecurityEvent(
        timestamp=data.timestamp,
        inverter_id=data.inverter_id,
        monitor_id=data.monitor_id,
        event_type="ML_ASSESSMENT",
        attack_type=(
            "DDoS"
            if prediction["network_risk"] >= 0.5
            else None
        ),
        risk_level=prediction["risk_level"],
        ddos_probability=prediction["network_risk"],
        anomaly_score=prediction["sensor_risk"],
        action=mitigation["action"],
        description=(
            f"Monitor: {data.monitor_id}; "
            f"Combined risk: {prediction['final_risk']:.3f}; "
            f"network risk: {prediction['network_risk']:.3f}; "
            f"sensor risk: {prediction['sensor_risk']:.3f}; "
            f"IPs blocked/reported: {len(blocked_ips)}; "
            f"Response: {mitigation['message']}"
        ),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    # 9. Return complete response
    return {
        "status": "received",
        "id": telemetry.id,
        "inverter_id": telemetry.inverter_id,
        "monitor_id": telemetry.monitor_id,
        "timestamp": telemetry.timestamp,
        "ml_status": "success",
        "prediction": prediction,
        "mitigation": mitigation,
        "event_id": event.id,
        "blocked_ips": blocked_ips,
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
