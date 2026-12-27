import time

from src.data_sources.random_source import generate_cycle
from src.data_storage import save_measurements
from src.validation import validate_measurement

#CYCLES = 200

while True:

    measurements = generate_cycle()

    valid_measurements = []

    for measurement in measurements:

        if validate_measurement(measurement):
            valid_measurements.append(measurement)
        else:
            print("Mesure invalide :", measurement)

    if valid_measurements:
        save_measurements(valid_measurements)

    print(f"{len(valid_measurements)} mesures valides enregistrees.")

    time.sleep(1)