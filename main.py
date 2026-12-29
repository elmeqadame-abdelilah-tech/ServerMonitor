"""Générateur : lit les mesures, les analyse et les enregistre."""

import sys
import time

from src.anomaly_detection import analyze_measurement
from src.data_sources.data_reader import read_measurements
from src.data_sources.random_source import generate_cycle
from src.data_storage import (
    save_anomaly,
    save_incident,
    save_measurement
)
from src.incident_management import process_incident
from src.validation import validate_measurement

CSV_INPUT = "data/input_measurements_200.csv"


def process_measurement(measurement, method):
    """Valide, analyse, sauvegarde et affiche une mesure."""

    if not validate_measurement(measurement):
        print("Mesure invalide :", measurement)
        return

    result = analyze_measurement(measurement, method)

    save_measurement(result)

    if result["status"] == "Anomalie":
        save_anomaly(result)

    incident = process_incident(result)

    if incident is not None:
        save_incident(incident)
        print("Incident", incident["incident_id"], ":", incident["status"])

    print(
        f"{result['server_id']} | "
        f"CPU: {result['cpu']}% | "
        f"Memory: {result['memory']}% | "
        f"Status: {result['status']}"
    )


def run_random(method):
    while True:
        for measurement in generate_cycle():
            process_measurement(measurement, method)

        time.sleep(1)


def run_csv(method):
    count = 0

    for measurement in read_measurements(CSV_INPUT):
        process_measurement(measurement, method)
        count += 1
        time.sleep(1)

    if count == 0:
        print("Aucune mesure trouvée dans le fichier CSV.")
    else:
        print("Lecture du fichier CSV terminée.")


def run_real(method):
    from src.data_sources.real_source import collect_measurement

    while True:
        process_measurement(collect_measurement("Server_1"), method)


def main():
    if len(sys.argv) > 2:
        method = sys.argv[1].strip()
        source = sys.argv[2].strip()
    else:
        method = "fixed"
        source = "random"

    if source == "random":
        run_random(method)
    elif source == "csv":
        run_csv(method)
    elif source == "real":
        run_real(method)
    else:
        print("Source inconnue :", source)


if __name__ == "__main__":
    main()