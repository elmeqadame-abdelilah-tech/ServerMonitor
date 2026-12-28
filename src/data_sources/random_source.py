
import random
from datetime import datetime

SERVERS = ["Server_1", "Server_2", "Server_3"]


def generate_measurement(server_id):

    measurement = {
        "timestamp": datetime.now(),
        "server_id": server_id,
        "cpu": round(random.uniform(10, 100), 2),  #I changed
        "memory": round(random.uniform(20, 100), 2) #I changed +2
    }

    return measurement


def generate_cycle():

    measurements = []

    for server in SERVERS:

        measurement = generate_measurement(server)

        measurements.append(measurement)

    return measurements
