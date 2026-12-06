
import sys
from pathlib import Path

import pandas as pd

# Absolute path to your friend's extracted ML project.
ML_PROJECT_ROOT = Path(
    r"C:\Users\user\Downloads\ML-part-of-DDoS-attack-on-Solar-Inverters-main"
) / "ML-part-of-DDoS-attack-on-Solar-Inverters-main"

if not (ML_PROJECT_ROOT / "models" / "realtime_xgboost.pkl").is_file():
    raise FileNotFoundError(
        f"ML model not found in: {ML_PROJECT_ROOT}"
    )

# The ML code uses project-relative paths for model and
# calibration files, so initialize it from its own root.
ml_root_string = str(ML_PROJECT_ROOT)
if ml_root_string not in sys.path:
    sys.path.insert(0, ml_root_string)

from src.detection.realtime_risk_engine import RealTimeRiskEngine


class MLService:
    def __init__(self):
        self.engine = None

    def load(self):
        if self.engine is None:
            import os

            previous_directory = os.getcwd()
            try:
                os.chdir(ML_PROJECT_ROOT)
                self.engine = RealTimeRiskEngine()
            finally:
                os.chdir(previous_directory)

    def predict(self, telemetry):
        self.load()

        # The model requires these six features in this order.
        if telemetry.max_requests_per_ip is None:
            raise ValueError(
                "max_requests_per_ip is required for ML prediction"
            )

        network_features = pd.DataFrame([{
            "pps": telemetry.pps,
            "bps": telemetry.bps,
            "avg_packet_size": telemetry.avg_packet_size,
            "unique_ips": telemetry.unique_source_ips,
            "max_requests_per_ip": telemetry.max_requests_per_ip,
            "ip_entropy": telemetry.ip_entropy,
        }])

        # Sensor readings must be supplied; do not fabricate them.
        if any(value is None for value in (
            telemetry.pv_voltage,
            telemetry.pv_current,
            telemetry.frequency,
            telemetry.thd,
        )):
            raise ValueError(
                "Voltage, current, frequency, and THD "
                "are required for combined risk prediction"
            )

        sensor_features = pd.DataFrame([{
            "voltage": telemetry.pv_voltage,
            "current": telemetry.pv_current,
            "frequency": telemetry.frequency,
            "thd": telemetry.thd,
        }])

        result = self.engine.predict(
            network_features=network_features,
            sensor_features=sensor_features,
        )

        return {
            "network_risk": float(result["network_risk"][0]),
            "sensor_risk": float(result["sensor_risk"][0]),
            "final_risk": float(result["final_risk"][0]),
            "risk_level": result["risk_level"][0],
        }


ml_service = MLService()
