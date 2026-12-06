"""
from datetime import datetime
from pydantic import BaseModel, Field


class TelemetryData(BaseModel):

    timestamp: datetime

    inverter_id: str = Field(..., min_length=1)

    # Unique identity of the sending computer
    monitor_id: str = Field(default="MONITOR_01", min_length=1)

    # Network traffic features
    pps: float = Field(..., ge=0)
    bps: float = Field(..., ge=0)
    unique_source_ips: int = Field(..., ge=0)
    avg_packet_size: float = Field(..., ge=0)
    ip_entropy: float = Field(..., ge=0)

    max_requests_per_ip: float | None = Field(
        default=None, ge=0
    )

    # Solar inverter measurements
    pv_voltage: float | None = Field(default=None, ge=0)
    pv_current: float | None = Field(default=None, ge=0)
    frequency: float | None = Field(default=None, ge=0)
    thd: float | None = Field(default=None, ge=0)
"""
from datetime import datetime
from pydantic import BaseModel, Field


class SourceIPInfo(BaseModel):
    ip: str
    requests: int = Field(..., ge=0)


class TelemetryData(BaseModel):

    timestamp: datetime

    inverter_id: str = Field(..., min_length=1)

    # Unique identity of the sending computer
    monitor_id: str = Field(default="MONITOR_01", min_length=1)

    # Network traffic features
    pps: float = Field(..., ge=0)
    bps: float = Field(..., ge=0)
    unique_source_ips: int = Field(..., ge=0)
    avg_packet_size: float = Field(..., ge=0)
    ip_entropy: float = Field(..., ge=0)

    max_requests_per_ip: float | None = Field(
        default=None, ge=0
    )

    # Source IP information for simulated blocking
    source_ip_counts: dict[str, int] = Field(default_factory=dict)

    top_source_ips: list[SourceIPInfo] = Field(default_factory=list)

    # Solar inverter measurements
    pv_voltage: float | None = Field(default=None, ge=0)
    pv_current: float | None = Field(default=None, ge=0)
    frequency: float | None = Field(default=None, ge=0)
    thd: float | None = Field(default=None, ge=0)