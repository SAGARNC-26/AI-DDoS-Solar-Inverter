from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.database.models import IPBlock


# Default temporary block duration
DEFAULT_BLOCK_SECONDS = 60


def get_active_block(db: Session, ip_address: str, monitor_id: str = None):
    """Return an active block for an IP, if one exists."""

    now = datetime.utcnow()

    query = db.query(IPBlock).filter(
        IPBlock.ip_address == ip_address,
        IPBlock.status == "ACTIVE",
        IPBlock.blocked_until > now,
    )

    if monitor_id:
        query = query.filter(IPBlock.monitor_id == monitor_id)

    return query.order_by(IPBlock.created_at.desc()).first()


def block_ip(
    db: Session,
    ip_address: str,
    monitor_id: str,
    inverter_id: str,
    reason: str,
    risk_score: float,
    duration_seconds: int = DEFAULT_BLOCK_SECONDS,
    attempts: int = 0,
):
    """Create or extend a temporary simulated IP block."""

    now = datetime.utcnow()

    existing = get_active_block(db, ip_address, monitor_id)

    if existing:
        # The IP has appeared again while it was blocked.
        existing.attempts_during_block += max(1, attempts)
        existing.last_attempt_at = now

        # Extend its block timer.
        existing.blocked_until = now + timedelta(
            seconds=duration_seconds
        )

        existing.risk_score = risk_score
        existing.reason = reason

        db.commit()
        db.refresh(existing)

        return existing, "EXTENDED"

    # Mark previous expired records for this IP/monitor.
    expired_records = db.query(IPBlock).filter(
        IPBlock.ip_address == ip_address,
        IPBlock.monitor_id == monitor_id,
        IPBlock.status == "ACTIVE",
        IPBlock.blocked_until <= now,
    ).all()

    for record in expired_records:
        record.status = "EXPIRED"

    # Create a new temporary block.
    new_block = IPBlock(
        ip_address=ip_address,
        monitor_id=monitor_id,
        inverter_id=inverter_id,
        reason=reason,
        risk_score=risk_score,
        created_at=now,
        blocked_until=now + timedelta(seconds=duration_seconds),
        attempts_during_block=0,
        last_attempt_at=None,
        status="ACTIVE",
    )

    db.add(new_block)
    db.commit()
    db.refresh(new_block)

    return new_block, "CREATED"


def record_blocked_attempt(
    db: Session,
    ip_address: str,
    monitor_id: str = None,
    attempt_count: int = 1,
):
    """Record traffic reported from an IP that is currently blocked."""

    block = get_active_block(db, ip_address, monitor_id)

    if not block:
        return None

    block.attempts_during_block += max(1, attempt_count)
    block.last_attempt_at = datetime.utcnow()

    db.commit()
    db.refresh(block)

    return block


def expire_old_blocks(db: Session):
    """Mark expired temporary blocks as EXPIRED."""

    now = datetime.utcnow()

    expired = db.query(IPBlock).filter(
        IPBlock.status == "ACTIVE",
        IPBlock.blocked_until <= now,
    ).all()

    for block in expired:
        block.status = "EXPIRED"

    if expired:
        db.commit()

    return len(expired)


def get_all_blocks(db: Session, active_only: bool = False):
    """Return block records, newest first."""

    expire_old_blocks(db)

    query = db.query(IPBlock)

    if active_only:
        query = query.filter(IPBlock.status == "ACTIVE")

    return query.order_by(IPBlock.created_at.desc()).all()


def unblock_ip(db: Session, block_id: int):
    """Manually remove a simulated block."""

    block = db.query(IPBlock).filter(
        IPBlock.id == block_id
    ).first()

    if not block:
        return None

    block.status = "UNBLOCKED"
    block.blocked_until = datetime.utcnow()

    db.commit()
    db.refresh(block)

    return block