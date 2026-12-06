
from sqlalchemy import Column, DateTime, Float, Integer, String

from app.database.database import Base


class Telemetry(Base):

    __tablename__ = "telemetry"

    id = Column(Integer, primary_key=True, index=True)

    timestamp = Column(DateTime, nullable=False)
    inverter_id = Column(String, nullable=False, index=True)

    # Monitor identification
    monitor_id = Column(
        String,
        nullable=False,
        default="MONITOR_01",
        index=True
    )

    pps = Column(Float, nullable=False)
    bps = Column(Float, nullable=False)
    unique_source_ips = Column(Integer, nullable=False)
    avg_packet_size = Column(Float, nullable=False)
    ip_entropy = Column(Float, nullable=False)

    pv_voltage = Column(Float, nullable=True)
    pv_current = Column(Float, nullable=True)
    frequency = Column(Float, nullable=True)
    thd = Column(Float, nullable=True)

    max_requests_per_ip = Column(Float, nullable=True)


class SecurityEvent(Base):

    __tablename__ = "security_events"

    id = Column(Integer, primary_key=True, index=True)

    timestamp = Column(DateTime, nullable=False)
    inverter_id = Column(String, nullable=False, index=True)

    event_type = Column(String, nullable=False)
    attack_type = Column(String, nullable=True)

    risk_level = Column(String, nullable=False)

    ddos_probability = Column(Float, nullable=True)
    anomaly_score = Column(Float, nullable=True)

    action = Column(String, nullable=True)
    source_ip = Column(String, nullable=True)

    description = Column(String, nullable=True)
