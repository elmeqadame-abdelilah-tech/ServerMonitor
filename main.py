import sys

if len(sys.argv) > 2:
    choice_detection = sys.argv[1].strip()
    choice_data_src = sys.argv[2].strip()
    if choice_detection == "1":
        method = "fixed"
    else:
        method = "average"
    if choice_data_src == "1":
        source = "random"
    elif choice_data_src == "2":
        source = "csv"
    elif choice_data_src == "3":
        source = "real"
    else:
        raise ValueError("Source invalide.")
else:
    method = "fixed"
    source = "random"

import time

from src.data_sources.random_source import generate_cycle
from src.data_sources.data_reader import read_measurements
from src.data_sources.real_source import collect_measurement

from src.validation import validate_measurement
from src.anomaly_detection import analyze_measurement
from src.incident_management import process_incident
from src.data_storage import (
    save_measurement,
    save_anomaly,
    save_incident
)


# ==================================================
# 1. TRAITEMENT COMMUN DES MESURES
# ==================================================

def process_measurement(measurement):

    # 1. Validation
    if not validate_measurement(measurement):
        print("Mesure invalide :", measurement)
        return

    # 2. Analyse
    result = analyze_measurement(measurement, method)

    # 3. Sauvegarde de la mesure
    save_measurement(result)

    # 4. Sauvegarde des anomalies
    if result["status"] == "Anomalie":
        save_anomaly(result)

    # 5. Gestion des incidents
    incident = process_incident(result)

    if incident is not None:
        save_incident(incident)

    # 6. Affichage
    print(
        f"{result['server_id']} | "
        f"CPU: {result['cpu']}% | "
        f"Memory: {result['memory']}% | "
        f"Status: {result['status']}"
    )


# ==================================================
# 2. EXECUTION SELON LA SOURCE CHOISIE
# ==================================================

if source == "random":

    while True:

        measurements = generate_cycle()

        for measurement in measurements:
            process_measurement(measurement)

        print("-" * 50)

        time.sleep(1)


elif source == "csv":

    file_path = "data/input_measurements_200.csv"

    measurement_count = 0

    for measurement in read_measurements(file_path):

        process_measurement(measurement)

        measurement_count += 1

        time.sleep(1)

    if measurement_count == 0:
        print("Aucune mesure trouvee dans le fichier CSV.")

    else:
        print("-" * 50)
        print("Lecture du fichier CSV terminee.")
elif source == "real":

    server_id = "Server_1"

    while True:

        measurement = collect_measurement(server_id)

        process_measurement(measurement)

        print("-" * 50)
