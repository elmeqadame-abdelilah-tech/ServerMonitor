import csv
import os


MEASUREMENTS_FILE = "data/measurements.csv"
ANOMALIES_FILE = "data/anomalies.csv"
INCIDENTS_FILE = "data/incidents.csv"


def save_measurement(measurement):
    """
    Enregistre une mesure dans measurements.csv.
    """

    os.makedirs("data", exist_ok=True)

    fieldnames = [
        "timestamp",
        "server_id",
        "cpu",
        "memory",
        "status"
    ]

    file_exists = os.path.exists(MEASUREMENTS_FILE)

    with open(MEASUREMENTS_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        if not file_exists or os.path.getsize(MEASUREMENTS_FILE) == 0:
            writer.writeheader()

        writer.writerow({
            "timestamp": measurement["timestamp"],
            "server_id": measurement["server_id"],
            "cpu": measurement["cpu"],
            "memory": measurement["memory"],
            "status": measurement["status"]
        })


def save_anomaly(result):
    """
    Enregistre une seule ligne par mesure anormale.
    """

    os.makedirs("data", exist_ok=True)

    fieldnames = [
        "timestamp",
        "server_id",
        "cpu",
        "memory",
        "anomalies"
    ]

    file_exists = os.path.exists(ANOMALIES_FILE)

    with open(ANOMALIES_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        if not file_exists or os.path.getsize(ANOMALIES_FILE) == 0:
            writer.writeheader()

        if result["status"] == "Anomalie":
            writer.writerow({
                "timestamp": result["timestamp"],
                "server_id": result["server_id"],
                "cpu": result["cpu"],
                "memory": result["memory"],
                "anomalies": str(result["anomalies"])
            })

def save_incident(incident):

    file_exists = os.path.exists(INCIDENTS_FILE)

    if not file_exists:
        os.makedirs("data", exist_ok=True)

    rows = []

    if file_exists:
        with open(INCIDENTS_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)
            rows = list(reader)

    incident_exists = False

    for row in rows:
        if row["incident_id"] == str(incident["incident_id"]):
            row.update({
                "server_id": incident["server_id"],
                "start_time": incident["start_time"],
                "end_time": incident["end_time"],
                "duration": incident["duration"],
                "missing_measurements": incident["missing_measurements"],
                "status": incident["status"]
            })

            incident_exists = True
            break

    if not incident_exists:
        rows.append(incident)

    fieldnames = [
        "incident_id",
        "server_id",
        "start_time",
        "end_time",
        "duration",
        "missing_measurements",
        "status"
    ]

    with open(INCIDENTS_FILE, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(rows)