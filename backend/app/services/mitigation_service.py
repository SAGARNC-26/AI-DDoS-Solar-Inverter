
def get_mitigation_response(risk_level: str):
    """
    Generate a safe, simulated mitigation response.
    No real network traffic is blocked.
    """

    risk = risk_level.upper()

    if risk == "LOW":
        return {
            "action": "MONITOR",
            "message": "Traffic is normal. Continue monitoring.",
            "mitigation_status": "NO_ACTION_REQUIRED"
        }

    elif risk == "MEDIUM":
        return {
            "action": "ALERT",
            "message": "Suspicious traffic detected. Increase monitoring and raise an alert.",
            "mitigation_status": "ALERT_GENERATED"
        }

    elif risk == "HIGH":
        return {
            "action": "SIMULATED_MITIGATION",
            "message": "High-risk traffic detected. Simulated mitigation has been triggered.",
            "mitigation_status": "SIMULATION_TRIGGERED"
        }

    return {
        "action": "MONITOR",
        "message": "Unknown risk level. Continue monitoring.",
        "mitigation_status": "UNKNOWN_RISK"
    }
