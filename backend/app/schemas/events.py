
from datetime import datetime

from pydantic import BaseModel


class SecurityEventCreate(BaseModel):
    timestamp: datetime
    inverter_id: str

    monitor_id: str = "MONITOR_01"

    event_type: str
    attack_type: str | None = None

    risk_level: str

    ddos_probability: float | None = None
    anomaly_score: float | None = None

    action: str | None = None
    source_ip: str | None = None

    description: str | None = None
