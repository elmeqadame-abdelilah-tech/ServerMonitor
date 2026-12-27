import os
import subprocess
import sys
import time

CSV_FILES = ["data/measurements.csv", "data/anomalies.csv"]


def reset_csv():
    """Supprime les anciens fichiers CSV pour repartir sur une exécution propre."""
    for path in CSV_FILES:
        if os.path.exists(path):
            os.remove(path)
            print(f"Ancien fichier '{path}' supprimé.")


def main():
    reset_csv()

    print("Lancement de la génération de données (main.py)...")
    generator_process = subprocess.Popen([sys.executable, "main.py"])

    # Petite pause pour laisser le temps au CSV d'être créé
    time.sleep(2)

    print("Lancement du dashboard Streamlit...")
    dashboard_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "src/dashboard.py"]
    )

    try:
        # On attend que l'utilisateur ferme le programme (Ctrl+C)
        dashboard_process.wait()
    except KeyboardInterrupt:
        print("\nArrêt en cours...")
    finally:
        # On ferme proprement les deux processus
        generator_process.terminate()
        dashboard_process.terminate()
        print("Application arrêtée.")


if __name__ == "__main__":
    main()