from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.services.ip_block_service import (
    get_all_blocks,
    unblock_ip,
)

router = APIRouter(
    prefix="/api/ip-blocks",
    tags=["IP Blocking"],
)


def serialize_block(block):
    now = datetime.utcnow()

    remaining = max(
        0,
        int((block.blocked_until - now).total_seconds())
    )

    return {
        "id": block.id,
        "ip_address": block.ip_address,
        "monitor_id": block.monitor_id,
        "inverter_id": block.inverter_id,
        "reason": block.reason,
        "risk_score": block.risk_score,
        "created_at": block.created_at,
        "blocked_until": block.blocked_until,
        "remaining_seconds": remaining,
        "attempts_during_block": block.attempts_during_block,
        "last_attempt_at": block.last_attempt_at,
        "status": block.status,
    }


@router.get("")
def list_ip_blocks(
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    blocks = get_all_blocks(db, active_only=active_only)

    return {
        "total": len(blocks),
        "blocks": [serialize_block(block) for block in blocks],
    }


@router.post("/{block_id}/unblock")
def manually_unblock_ip(
    block_id: int,
    db: Session = Depends(get_db),
):
    block = unblock_ip(db, block_id)

    if block is None:
        raise HTTPException(
            status_code=404,
            detail="IP block record not found",
        )

    return {
        "status": "success",
        "message": f"{block.ip_address} has been unblocked",
        "block": serialize_block(block),
    }