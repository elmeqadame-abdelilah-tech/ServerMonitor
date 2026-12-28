import time

from src.data_sources.random_source import generate_cycle
from data_reader import read_measurements

from src.validation import validate_measurement
from src.anomaly_detection import analyze_measurement
from src.incident_management import process_incident
from src.data_storage import (
    save_measurement,
    save_anomaly,
    save_incident
)


# ==================================================
# CHOIX DE LA SOURCE DE DONNEES
# ==================================================

print("Choisir la source de donnees :")
print("1. Generation aleatoire")
print("2. Lecture depuis un fichier CSV")

source_choice = input("Votre choix : ")

if source_choice == "1":
    source = "random"

elif source_choice == "2":
    source = "csv"

else:
    raise ValueError("Choix de source invalide.")


# ==================================================
# 2. CHOIX DE LA METHODE DE DETECTION
# ==================================================

print("\nChoisir la methode de detection :")
print("1. Seuils fixes")
print("2. Moyenne des cinq mesures precedentes")

method_choice = input("Votre choix : ")

if method_choice == "1":
    method = "fixed"

elif method_choice == "2":
    method = "average"

else:
    raise ValueError("Choix de methode invalide.")


# ==================================================
# 3. TRAITEMENT COMMUN DES MESURES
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
# 4. EXECUTION SELON LA SOURCE CHOISIE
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

    if measurement_count == 0:
        print("Aucune mesure trouvee dans le fichier CSV.")

    else:
        print("-" * 50)
        print("Lecture du fichier CSV terminee.")
