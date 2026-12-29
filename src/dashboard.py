import sys
import os
import pandas as pd
import plotly.express as px
import streamlit as st

from anomaly_detection import CPU_THRESHOLD, MEMORY_THRESHOLD
from reporting import generate_pdf_report, send_email_report

from dotenv import load_dotenv
load_dotenv()

if len(sys.argv) > 1:
    source = sys.argv[1].strip()
else:
    source = ""

# --- Configuration ---
st.set_page_config(page_title="Monitoring Serveurs", layout="wide")

MEASUREMENTS_PATH = "data/measurements.csv"
ANOMALIES_PATH = "data/anomalies.csv"
INCIDENTS_PATH = "data/incidents.csv"
if source == "real":
    SERVERS = ["Server_1"]
else:
    SERVERS = ["Server_1", "Server_2", "Server_3"]
SERVER_COLORS = {
    "Server_1": "#1f77b4",  # Blue
    "Server_2": "#ff7f0e",  # Orange
    "Server_3": "#2ca02c",  # Green
}
STOP_FLAG = "data/stop.flag"


# --- Fonctions helpers ---

def load_csv(path):
    """Charge un fichier CSV s'il existe et n'est pas vide."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return pd.DataFrame()

    try:
        df = pd.read_csv(path)
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame()

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.dropna(subset=["timestamp"]).sort_values("timestamp")

    return df


def create_chart(df, column, title, threshold):
    """Crée un graphique lisible avec la ligne de seuil fixe."""
    fig = px.line(
        df,
        x="timestamp",
        y=column,
        color="server_id",
        color_discrete_map=SERVER_COLORS,
        category_orders={"server_id": SERVERS},
        title=title,
        markers=True,
        range_y=[0, 105],
        height=380,
    )
    fig.update_traces(line=dict(width=3), marker=dict(size=8))
    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Seuil ({threshold}%)",
    )
    fig.update_layout(xaxis_title="Heure", yaxis_title="%", legend_title="Serveur")
    return fig


# --- Barre latérale ---
st.sidebar.title("Paramètres")

selected_servers = st.sidebar.multiselect("Serveurs", SERVERS, default=SERVERS)
nb_points = st.sidebar.slider("Dernières mesures affichées", 5, 50, 10)
auto_refresh = st.sidebar.toggle("Rafraîchissement auto", value=True)
refresh_rate = st.sidebar.slider("Intervalle (secondes)", 1, 10, 1)

st.sidebar.markdown("---")
if st.sidebar.button("🛑 Arrêter l'application"):
    os.makedirs("data", exist_ok=True)
    with open(STOP_FLAG, "w") as file:
        file.write("stop")
    st.success("Application arrêtée. Tu peux fermer cet onglet.")
    st.stop()


# --- Chargement des données ---
st.title("Surveillance des Performances Serveurs")

@st.fragment(run_every=refresh_rate if auto_refresh else None)
def show_dashboard():
    if not selected_servers:
        st.info("Sélectionne au moins un serveur dans la barre latérale.")
        return

    df = load_csv(MEASUREMENTS_PATH)
    if df.empty:
        st.warning("En attente des données dans data/measurements.csv...")
        return

    df = df[df["server_id"].isin(selected_servers)]
    if df.empty:
        st.info("Aucune mesure reçue pour les serveurs sélectionnés.")
        return

    df_anomalies = load_csv(ANOMALIES_PATH)
    if not df_anomalies.empty:
        df_anomalies = df_anomalies[df_anomalies["server_id"].isin(selected_servers)]

    df_incidents = load_csv(INCIDENTS_PATH)
    if not df_incidents.empty:
        df_incidents = df_incidents[df_incidents["server_id"].isin(selected_servers)].copy()
        df_incidents["is_open"] = df_incidents["status"].str.strip().str.lower() == "open"


    # --- 3 onglets clairs ---
    tab_live, tab_incidents, tab_data = st.tabs(["Serveurs", "Incidents", "Anomalies & PDF"])


    # === Onglet 1 : Cartes serveurs + Graphiques ===
    with tab_live:
        columns = st.columns(len(selected_servers), gap="large")

        for index, server in enumerate(selected_servers):
            server_df = df[df["server_id"] == server]
            has_open_incident = (
                not df_incidents.empty
                and df_incidents[df_incidents["server_id"] == server]["is_open"].any()
            )

            with columns[index]:
                with st.container(border=True):
                    st.subheader(server)

                    if server_df.empty:
                        st.info("En attente...")
                        continue

                    latest = server_df.iloc[-1]

                    if has_open_incident:
                        st.error("INCIDENT ACTIF")
                    elif latest["status"] == "Anomalie":
                        st.warning("ANOMALIE")
                    else:
                        st.success("NORMAL")

                    if len(server_df) >= 2:
                        prev = server_df.iloc[-2]
                        delta_cpu = latest["cpu"] - prev["cpu"]
                        delta_mem = latest["memory"] - prev["memory"]
                    else:
                        delta_cpu = 0.0
                        delta_mem = 0.0

                    c1, c2 = st.columns(2)
                    c1.metric("CPU", f"{latest['cpu']:.1f} %", f"{delta_cpu:+.1f} %")
                    c2.metric("Mémoire", f"{latest['memory']:.1f} %", f"{delta_mem:+.1f} %")
                    st.caption(f"Mesures reçues : {len(server_df)}")

        st.markdown("---")
        df_recent = df.groupby("server_id").tail(nb_points)

        fig_cpu = create_chart(df_recent, "cpu", "Utilisation CPU (%)", CPU_THRESHOLD)
        st.plotly_chart(fig_cpu, width="stretch")

        fig_mem = create_chart(df_recent, "memory", "Utilisation Mémoire (%)", MEMORY_THRESHOLD)
        st.plotly_chart(fig_mem, width="stretch")


    # === Onglet 2 : Incidents ===
    with tab_incidents:
        if df_incidents.empty:
            st.info("Aucun incident enregistré pour le moment.")
        else:
            active_count = int(df_incidents["is_open"].sum())
            closed_count = len(df_incidents) - active_count
            missing_total = int(
                pd.to_numeric(df_incidents["missing_measurements"], errors="coerce")
                .fillna(0)
                .sum()
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("Incidents actifs", active_count)
            m2.metric("Incidents clôturés", closed_count)
            m3.metric("Mesures manquantes", missing_total)

            clean_incidents = df_incidents.drop(columns=["is_open"])
            st.dataframe(clean_incidents, width="stretch", hide_index=True)



    # === Onglet 3 : Anomalies, données brutes & PDF ===
    with tab_data:
        st.subheader("Dernières anomalies")
        if df_anomalies.empty:
            st.info("Aucune anomalie enregistrée.")
        else:
            st.dataframe(
                df_anomalies.sort_values("timestamp", ascending=False).head(20),
                width="stretch",
                hide_index=True,
            )

        with st.expander("Voir les 15 dernières mesures brutes"):
            st.dataframe(
                df.tail(15).sort_values("timestamp", ascending=False),
                width="stretch",
                hide_index=True,
            )

        st.markdown("---")
        st.subheader("Rapport PDF")
        st.caption("Désactive le rafraîchissement auto avant de télécharger si le bouton se recharge.")

        if st.button("Générer le rapport PDF"):
            pdf_path = generate_pdf_report(df, incidents_df=df_incidents)
            with open(pdf_path, "rb") as file:
                st.download_button(
                    label="Télécharger le PDF",
                    data=file,
                    file_name="rapport_serveurs.pdf",
                    mime="application/pdf",
                )

        st.markdown("---")
        st.subheader("Envoyer le rapport par e-mail")
        st.caption("Désactive le rafraîchissement auto pour voir le message de confirmation après l'envoi.")

        recipient_email = st.text_input("Adresse du destinataire")

        if st.button("Envoyer le rapport par e-mail"):
            smtp_host = os.getenv("SMTP_HOST") or "localhost"
            smtp_port = int(os.getenv("SMTP_PORT") or 1025)
            smtp_user = os.getenv("SMTP_USER") or ""
            smtp_password = os.getenv("SMTP_PASS") or ""
            use_tls = (os.getenv("SMTP_USE_TLS") or "false").strip().lower() == "true"
            sender_email = os.getenv("SENDER_EMAIL") or "servermonitor@example.com"

            if not recipient_email:
                st.warning("Entre une adresse e-mail.")
            else:
                pdf_path = generate_pdf_report(df, incidents_df=df_incidents)
                try:
                    send_email_report(
                        smtp_host=smtp_host,
                        smtp_port=smtp_port,
                        smtp_user=smtp_user,
                        smtp_password=smtp_password,
                        sender_email=sender_email,
                        recipient_email=recipient_email,
                        subject="Rapport de surveillance des serveurs",
                        body="Bonjour,\n\nVeuillez trouver en pièce jointe le rapport PDF des serveurs.",
                        attachment_path=pdf_path,
                        use_tls=use_tls,
                    )
                    st.success(f"Rapport envoyé à {recipient_email} ! (voir http://localhost:8025)")
                except Exception as error:
                    st.error(f"Erreur lors de l'envoi : {error}")

show_dashboard()
