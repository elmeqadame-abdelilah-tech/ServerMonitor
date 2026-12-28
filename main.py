
import time

from src.data_sources.random_source import generate_cycle
from src.validation import validate_measurement
from src.anomaly_detection import analyze_measurement
from src.incident_management import process_incident
from src.data_storage import save_measurement, save_anomaly, save_incident


# Choix de la méthode de détection
print("Choisir la methode de detection :")
print("1. Seuils fixes")
print("2. Moyenne des cinq mesures precedentes")

choice = input("Votre choix : ")

if choice == "1":
    method = "fixed"
elif choice == "2":
    method = "average"
else:
    raise ValueError("Choix invalide. Choisir 1 ou 2.")


#CYCLES = 200

while True:

    # 1. Génération des mesures
    measurements = generate_cycle()

    for measurement in measurements:

        # 2. Validation
        if not validate_measurement(measurement):
            print("Mesure invalide :", measurement)
            continue

        # 3. Analyse
        result = analyze_measurement(measurement, method)

        # 4. Sauvegarde de toutes les mesures
        save_measurement(result)

        # 5. Sauvegarde des anomalies
        if result["status"] == "Anomalie":
            save_anomaly(result)

        # 6. Gestion des incidents
        incident = process_incident(result)

        if incident is not None:
            save_incident(incident)

        # 7. Affichage
        print(
            f"{result['server_id']} | "
            f"CPU: {result['cpu']}% | "
            f"Memory: {result['memory']}% | "
            f"Status: {result['status']}"
        )

    print("-" * 50)

    time.sleep(1)
