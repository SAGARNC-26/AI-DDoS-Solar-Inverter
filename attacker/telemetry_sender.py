"""
import requests
from datetime import datetime


BACKEND_URL = "http://127.0.0.1:8000/api/telemetry"


class TelemetrySender:

    def send(self, metrics, inverter_id="INV-TEST-01"):
        payload = {
            "timestamp": datetime.now().isoformat(),
            "inverter_id": inverter_id,

            # Network features
            "pps": metrics["pps"],
            "bps": metrics["bps"],
            "avg_packet_size": metrics["avg_packet_size"],
            "unique_source_ips": metrics["unique_ips"],
            "max_requests_per_ip": metrics["max_requests_per_ip"],
            "ip_entropy": metrics["ip_entropy"],

            # Test inverter sensor readings
            "pv_voltage": 230,
            "pv_current": 8.5,
            "frequency": 50,
            "thd": 2.5
        }

        try:
            response = requests.post(
                BACKEND_URL,
                json=payload,
                timeout=15
            )

            response.raise_for_status()

            result = response.json()

            print("\nTELEMETRY SENT SUCCESSFULLY")
            print("-" * 35)
            print("Status:", result.get("status"))
            print("ML Status:", result.get("ml_status"))

            if result.get("prediction"):
                print("\nML PREDICTION:")
                for key, value in result["prediction"].items():
                    print(f"{key}: {value}")

            if result.get("message"):
                print("Message:", result["message"])

            return result

        except requests.RequestException as error:
            print("\nBACKEND CONNECTION FAILED")
            print(error)
            return None


if __name__ == "__main__":
    print("Testing telemetry sender...")
    sender = TelemetrySender()

    test_metrics = {
        "pps": 96.02,
        "bps": 685559.98,
        "avg_packet_size": 892.47,
        "unique_ips": 99,
        "max_requests_per_ip": 13,
        "ip_entropy": 6.4681
    }

    sender.send(test_metrics)
"""
import requests
import os
from datetime import datetime

BACKEND_URL = "http://127.0.0.1:8000/api/telemetry"

MONITOR_ID = os.getenv("MONITOR_ID", "MONITOR_01")


class TelemetrySender:

    def send(self, metrics, inverter_id="INV-TEST-01"):

        payload = {
            "timestamp": datetime.now().isoformat(),
            "inverter_id": inverter_id,
            "monitor_id": MONITOR_ID,

            # Network features
            "pps": metrics["pps"],
            "bps": metrics["bps"],
            "avg_packet_size": metrics["avg_packet_size"],
            "unique_source_ips": metrics["unique_ips"],
            "max_requests_per_ip": metrics["max_requests_per_ip"],
            "ip_entropy": metrics["ip_entropy"],

            # Source IP information for simulated blocking
            "source_ip_counts": metrics.get("source_ip_counts", {}),
            "top_source_ips": metrics.get("top_source_ips", []),

            # Simulated inverter sensor readings
            "pv_voltage": 230,
            "pv_current": 8.5,
            "frequency": 50,
            "thd": 2.5
        }

        try:
            response = requests.post(
                BACKEND_URL,
                json=payload,
                timeout=15
            )

            response.raise_for_status()

            result = response.json()

            print("\nTELEMETRY SENT SUCCESSFULLY")
            print("-" * 35)
            print("Status:", result.get("status"))
            print("ML Status:", result.get("ml_status"))

            if result.get("prediction"):
                print("\nML PREDICTION:")
                for key, value in result["prediction"].items():
                    print(f"{key}: {value}")

            if result.get("message"):
                print("Message:", result.get("message"))

            return result

        except requests.RequestException as error:
            print("\nBACKEND CONNECTION FAILED")
            print(error)
            return None


if __name__ == "__main__":

    print("Testing telemetry sender...")

    sender = TelemetrySender()

    test_metrics = {
        "pps": 96.02,
        "bps": 685559.98,
        "avg_packet_size": 892.47,
        "unique_ips": 99,
        "max_requests_per_ip": 13,
        "ip_entropy": 6.4681,

        # Sample source IP data
        "source_ip_counts": {
            "198.51.100.10": 13,
            "198.51.100.20": 10,
            "198.51.100.30": 8
        },

        "top_source_ips": [
            {"ip": "198.51.100.10", "requests": 13},
            {"ip": "198.51.100.20", "requests": 10},
            {"ip": "198.51.100.30", "requests": 8}
        ]
    }

    sender.send(test_metrics)