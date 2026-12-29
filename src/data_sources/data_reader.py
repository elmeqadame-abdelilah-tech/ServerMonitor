import csv
from datetime import datetime

def read_measurements(file_path):
    with open(file_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            measurement = {
                "timestamp": datetime.fromisoformat(row["timestamp"]),
                "server_id": row["server_id"],
                "cpu": float(row["cpu"]),
                "memory": float(row["memory"])
            }

            yield measurement