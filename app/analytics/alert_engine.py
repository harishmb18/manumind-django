def evaluate_machine_alerts(availability, performance, oee):
    alerts = []

    if oee < 0.6:
        alerts.append({
            "type": "LOW_OEE",
            "message": "OEE dropped below 60%",
            "severity": "HIGH"
        })

    if performance < 0.8:
        alerts.append({
            "type": "LOW_PERFORMANCE",
            "message": "Performance below 80%",
            "severity": "MEDIUM"
        })

    if availability < 0.7:
        alerts.append({
            "type": "LOW_AVAILABILITY",
            "message": "Availability below 70%",
            "severity": "MEDIUM"
        })

    return alerts