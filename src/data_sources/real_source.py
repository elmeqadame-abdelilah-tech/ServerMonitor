import psutil
from datetime import datetime


def collect_measurement(server_id):

    measurement = {
        "timestamp": datetime.now(),
        "server_id": server_id,
        "cpu": psutil.cpu_percent(interval=1),
        "memory": psutil.virtual_memory().percent
    }

    return measurement