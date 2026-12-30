from config.config import CPU_THRESHOLD,MEMORY_THRESHOLD,HISTORY_SIZE,DEVIATION_LIMIT
measurement_history = {}

def initialize_server_history(server_id):

    if server_id not in measurement_history:
        measurement_history[server_id] = {
            "cpu": [],
            "memory": []
        }


def calculate_average(history):

    return sum(history) / len(history)


def update_history(server_id, cpu, memory):
    """Ajoute les valeurs à l'historique (None = valeur ignorée)."""

    initialize_server_history(server_id)

    history = measurement_history[server_id]

    if cpu is not None:
        history["cpu"].append(cpu)

    if memory is not None:
        history["memory"].append(memory)

    if len(history["cpu"]) > HISTORY_SIZE:
        history["cpu"].pop(0)

    if len(history["memory"]) > HISTORY_SIZE:
        history["memory"].pop(0)


def analyze_measurement(measurement, method="fixed"):
    """
    Analyse une mesure selon la méthode choisie :
    - fixed : seuils fixes
    - average : écart à la moyenne des cinq mesures précédentes
    """

    cpu = measurement["cpu"]
    memory = measurement["memory"]
    server_id = measurement["server_id"]

    initialize_server_history(server_id)

    history = measurement_history[server_id]

    anomalies = []

    cpu_anomaly = False
    memory_anomaly = False

    if method == "fixed":

        cpu_anomaly = cpu > CPU_THRESHOLD
        memory_anomaly = memory > MEMORY_THRESHOLD

        if cpu_anomaly:
            anomalies.append({
                "metric": "CPU",
                "value": cpu,
                "threshold": CPU_THRESHOLD
            })

        if memory_anomaly:
            anomalies.append({
                "metric": "Memory",
                "value": memory,
                "threshold": MEMORY_THRESHOLD
            })

    elif method == "average":

        if len(history["cpu"]) == HISTORY_SIZE:

            cpu_average = calculate_average(history["cpu"])

            cpu_anomaly = (
                abs(cpu - cpu_average) > DEVIATION_LIMIT
            )

            if cpu_anomaly:
                anomalies.append({
                    "metric": "CPU",
                    "value": cpu,
                    "threshold": DEVIATION_LIMIT
                })

        if len(history["memory"]) == HISTORY_SIZE:

            memory_average = calculate_average(history["memory"])

            memory_anomaly = (
                abs(memory - memory_average) > DEVIATION_LIMIT
            )

            if memory_anomaly:
                anomalies.append({
                    "metric": "Memory",
                    "value": memory,
                    "threshold": DEVIATION_LIMIT
                })

    else:
        raise ValueError("Méthode inconnue : choisir fixed ou average")

    status = "Anomalie" if anomalies else "Normal"

    result = {
        "timestamp": measurement["timestamp"],
        "server_id": server_id,
        "cpu": cpu,
        "memory": memory,
        "cpu_anomaly": cpu_anomaly,
        "memory_anomaly": memory_anomaly,
        "anomalies": anomalies,
        "status": status
    }

    # Méthode "average" : une valeur anormale n'entre pas dans la moyenne
    new_cpu = cpu
    new_memory = memory

    if method == "average" and cpu_anomaly:
        new_cpu = None

    if method == "average" and memory_anomaly:
        new_memory = None

    update_history(server_id, new_cpu, new_memory)

    return result
