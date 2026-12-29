import csv
from datetime import datetime

def read_measurements(file_path):
    """Lit le CSV ligne par ligne ; les lignes illisibles sont ignorées."""
    with open(file_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            try:
                measurement = {
                    "timestamp": datetime.fromisoformat(row["timestamp"]),
                    "server_id": row["server_id"],
                    "cpu": float(row["cpu"]),
                    "memory": float(row["memory"])
                }
            except (KeyError, TypeError, ValueError) as error:
                print("Ligne", reader.line_num, "ignorée :", error)
                continue

            yield measurement
