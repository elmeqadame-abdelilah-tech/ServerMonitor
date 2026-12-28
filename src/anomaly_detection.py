CPU_THRESHOLD = 70
MEMORY_THRESHOLD = 70


def analyze_measurement(measurement):
    """
    Analyse une mesure et détecte les anomalies
    selon des seuils fixes.
    """

    cpu_anomaly = measurement["cpu"] > CPU_THRESHOLD
    memory_anomaly = measurement["memory"] > MEMORY_THRESHOLD

    anomalies = []

    if cpu_anomaly:
        anomalies.append({
            "metric": "CPU",
            "value": measurement["cpu"],
            "threshold": CPU_THRESHOLD
        })

    if memory_anomaly:
        anomalies.append({
            "metric": "Memory",
            "value": measurement["memory"],
            "threshold": MEMORY_THRESHOLD
        })

    status = "Anomalie" if anomalies else "Normal"

    result = {
        "timestamp": measurement["timestamp"],
        "server_id": measurement["server_id"],
        "cpu": measurement["cpu"],
        "memory": measurement["memory"],
        "cpu_anomaly": cpu_anomaly,
        "memory_anomaly": memory_anomaly,
        "anomalies": anomalies,
        "status": status
    }

    return result