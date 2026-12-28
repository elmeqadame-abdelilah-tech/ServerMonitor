import os
import subprocess
import sys
import time

CSV_FILES = [
    "data/measurements.csv",
    "data/anomalies.csv",
    "data/incidents.csv",
]
STOP_FLAG = "data/stop.flag"


def cleanup_files():
    """Supprime les anciens CSV et un éventuel ancien signal d'arrêt."""
    for path in CSV_FILES + [STOP_FLAG]:
        if os.path.exists(path):
            os.remove(path)
            print(f"Ancien fichier '{path}' supprimé.")


def main():
    cleanup_files()

    print("Lancement de la génération de données (main.py)...")
    generator_process = subprocess.Popen([sys.executable, "main.py"])

    # Petite pause pour laisser le temps au CSV d'être créé
    time.sleep(2)

    print("Lancement du dashboard Streamlit...")
    dashboard_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "src/dashboard.py"]
    )

    try:
        # poll() retourne None tant que Streamlit est encore en cours d'exécution
        while dashboard_process.poll() is None:
            if os.path.exists(STOP_FLAG):
                print("\nArrêt demandé depuis le dashboard...")
                time.sleep(1)  # Laisse le temps au message de s'afficher
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nArrêt demandé depuis le terminal...")
    finally:
        generator_process.terminate()
        dashboard_process.terminate()
        if os.path.exists(STOP_FLAG):
            os.remove(STOP_FLAG)
        print("Application arrêtée.")


if __name__ == "__main__":
    main()