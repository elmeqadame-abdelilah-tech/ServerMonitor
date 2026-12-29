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


# ==================================================
# CHOIX DE LA METHODE DE DETECTION
# ==================================================

def ask_detection_method():
    """Demande la méthode dans le terminal avant de lancer Streamlit."""
    while True:
        print("Choisir la méthode de détection :")
        print("1. Seuils fixes")
        print("2. Moyenne des cinq mesures précédentes")
        choice = input("Votre choix : ").strip()
        if choice in ["1", "2"]:
            if choice == "1":
                return "fixed"
            else:
                return "average"
        print("Choix invalide. Choisir 1 ou 2.\n")

# ==================================================
# CHOIX DE LA SOURCE DE DONNEES
# ==================================================

def ask_data_source():
    while True:
        print("Choisir la source de donnees :")
        print("1. Generation aleatoire")
        print("2. Lecture depuis un fichier CSV")
        print("3. Mesures reelles du PC")

        choice = input("Votre choix : ").strip()

        if choice in ["1", "2", "3"]:
            if choice == "1":
                return "random"
            elif choice == "2":
                return "csv"
            elif choice == "3":
                return "real"

        print("Choix invalide.\n")

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    choice_detection = ask_detection_method()
    choice_data_src = ask_data_source()
    cleanup_files()

    print("Lancement de la génération de données (main.py)...")
    generator_process = subprocess.Popen([sys.executable, "main.py", 
                                          choice_detection, choice_data_src])

    # Petite pause pour laisser le temps au CSV d'être créé
    time.sleep(2)

    print("Lancement du dashboard Streamlit...")
    dashboard_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", 
         "src/dashboard.py", choice_data_src]
    )

    error_reported = False

    try:
        # poll() retourne None tant que Streamlit est encore en cours d'exécution
        while dashboard_process.poll() is None:
            if os.path.exists(STOP_FLAG):
                print("\nArrêt demandé depuis le dashboard...")
                time.sleep(1)  # Laisse le temps au message de s'afficher
                break

            # Signale une seule fois un générateur arrêté sur une erreur
            if not error_reported and generator_process.poll() not in (None, 0):
                print("\nERREUR : main.py s'est arrêté (voir le message ci-dessus).")
                print("Le dashboard ne recevra plus de nouvelles mesures.")
                error_reported = True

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