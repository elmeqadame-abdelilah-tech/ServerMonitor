import os
import subprocess
import sys
import time

CSV_PATH = "data/measurements.csv"


def reset_csv():
    """Supprime l'ancien fichier CSV pour repartir sur une exécution propre."""
    if os.path.exists(CSV_PATH):
        os.remove(CSV_PATH)
        print(f"Ancien fichier '{CSV_PATH}' supprimé.")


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