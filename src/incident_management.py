"""Ouverture et clôture des incidents."""

from config.config import ANOMALY_LIMIT, NORMAL_LIMIT

server_states = {}

next_incident_id = 1

def calculate_missing_measurements(last_timestamp, current_timestamp):

    if last_timestamp is None:
        return 0

    elapsed_seconds = (
        current_timestamp - last_timestamp
    ).total_seconds()

    missing = max(0, int(elapsed_seconds) - 1)

    return missing

def initialize_server_state():
    return {
        "consecutive_anomalies": 0,
        "consecutive_normal": 0,
        "active_incident": None,
        "last_timestamp": None,
        "pending_missing": 0
    }


def open_incident(server_id, timestamp, missing_measurements):
    global next_incident_id

    incident = {
        "incident_id": next_incident_id,
        "server_id": server_id,
        "start_time": timestamp,
        "end_time": None,
        "duration": None,
        "missing_measurements": missing_measurements,
        "status": "Open"
    }

    next_incident_id += 1

    return incident


def close_incident(incident, timestamp):
    incident["end_time"] = timestamp

    duration = timestamp - incident["start_time"]
    incident["duration"] = duration.total_seconds()

    incident["status"] = "Closed"

    return incident


def process_incident(result):
    server_id = result["server_id"]
    timestamp = result["timestamp"]

    if server_id not in server_states:
        server_states[server_id] = initialize_server_state()

    state = server_states[server_id]

    missing = calculate_missing_measurements(
        state["last_timestamp"],
        timestamp
    )

    state["last_timestamp"] = timestamp

    if state["active_incident"] is not None:
        state["active_incident"]["missing_measurements"] += missing

    is_anomaly = result["status"] == "Anomalie"

    if is_anomaly:
        state["consecutive_anomalies"] += 1
        state["consecutive_normal"] = 0

        if state["active_incident"] is None:

            state["pending_missing"] += missing

            if state["consecutive_anomalies"] >= ANOMALY_LIMIT:

                incident = open_incident(
                    server_id,
                    timestamp,
                    state["pending_missing"]
                )

                state["active_incident"] = incident
                state["pending_missing"] = 0

                return incident

    else:
        state["consecutive_anomalies"] = 0
        state["consecutive_normal"] += 1

        if state["active_incident"] is None:
            state["pending_missing"] = 0

        elif state["consecutive_normal"] >= NORMAL_LIMIT:

            incident = close_incident(
                state["active_incident"],
                timestamp
            )

            state["active_incident"] = None
            state["consecutive_anomalies"] = 0
            state["consecutive_normal"] = 0
            state["pending_missing"] = 0

            return incident

    return None
