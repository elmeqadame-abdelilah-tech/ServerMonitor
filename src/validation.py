
from datetime import datetime

SERVERS = ["Server_1", "Server_2", "Server_3"]


def validate_measurement(measurement):

    if not isinstance(measurement, dict):
        return False

    if not isinstance(measurement.get("timestamp"), datetime):
        return False

    if measurement.get("server_id") not in SERVERS:
        return False

    cpu = measurement.get("cpu")
    memory = measurement.get("memory")

    if not isinstance(cpu, (int, float)) or isinstance(cpu, bool):
        return False

    if not isinstance(memory, (int, float)) or isinstance(memory, bool):
        return False

    if not 0 <= cpu <= 100:
        return False

    if not 0 <= memory <= 100:
        return False

    return True