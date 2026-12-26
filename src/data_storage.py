
import csv
import os

CSV_FILE = "data/measurements.csv"

def save_measurements(measurements):

    os.makedirs("data", exist_ok=True)

    file_exists = os.path.exists(CSV_FILE)

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["timestamp", "server_id", "cpu", "memory"]
        )

        if not file_exists or os.path.getsize(CSV_FILE) == 0:
            writer.writeheader()

        writer.writerows(measurements)
