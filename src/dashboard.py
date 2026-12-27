import ast
import os
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from anomaly_detection import CPU_THRESHOLD, MEMORY_THRESHOLD
from reporting import generate_pdf_report

# --- Configuration générale ---
st.set_page_config(
    page_title="Monitoring Serveurs",
    page_icon="🖥️",
    layout="wide"
)

CSV_PATH = "data/measurements.csv"
ANOMALIES_PATH = "data/anomalies.csv"
SERVERS = ["Server_1", "Server_2", "Server_3"]


# --- Fonctions utilitaires ---

def load_csv(file_path):
    """Charge un fichier CSV et trie les lignes par date."""
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        return pd.DataFrame()

    try:
        df = pd.read_csv(file_path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()

    if df.empty or "timestamp" not in df.columns:
        return df

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"])
    df = df.sort_values("timestamp")
    return df


def keep_last_measurements(df, nb_points):
    """Garde uniquement les N dernières mesures pour chaque serveur."""
    parts = []

    for server in SERVERS:
        server_df = df[df["server_id"] == server]
        if not server_df.empty:
            parts.append(server_df.tail(nb_points))

    if not parts:
        return pd.DataFrame()

    return pd.concat(parts)


def format_anomalies(raw_text):
    """Transforme la chaîne de anomalies.csv en texte lisible."""
    try:
        items = ast.literal_eval(str(raw_text))
        if not isinstance(items, list):
            return str(raw_text)

        parts = []
        for item in items:
            metric = item.get("metric", "?")
            value = item.get("value", "?")
            threshold = item.get("threshold", "?")
            parts.append(f"{metric} ({value}% > {threshold}%)")
        return ", ".join(parts)
    except (ValueError, SyntaxError, TypeError, AttributeError):
        return str(raw_text)


def create_line_chart(df, column_name, title, y_label, threshold):
    """Crée un graphique grand format avec le seuil fixe et les anomalies marquées."""
    fig = px.line(
        df,
        x="timestamp",
        y=column_name,
        color="server_id",
        title=title,
        markers=True,
        range_y=[0, 105],
        height=420
    )

    # Rendre les lignes et les points normaux plus visibles
    fig.update_traces(line=dict(width=3), marker=dict(size=8))

    # Ligne horizontale pour le seuil fixe
    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Seuil fixe ({threshold}%)",
        annotation_position="top left"
    )

    # Points rouges "X" sur les mesures qui dépassent le seuil
    anomaly_points = df[df[column_name] > threshold]
    if not anomaly_points.empty:
        fig.add_trace(
            go.Scatter(
                x=anomaly_points["timestamp"],
                y=anomaly_points[column_name],
                mode="markers",
                name="Dépassement seuil",
                marker=dict(color="red", size=12, symbol="x")
            )
        )

    fig.update_layout(
        xaxis_title="Heure",
        yaxis_title=y_label,
        legend_title="Serveur",
        hovermode="x unified"
    )
    return fig


def build_summary_table(df, selected_servers):
    """Construit un tableau simple de statistiques (min, moyenne, max, anomalies)."""
    rows = []

    for server in selected_servers:
        server_df = df[df["server_id"] == server]
        if server_df.empty:
            continue

        nb_anomalies = len(server_df[server_df["status"] == "Anomalie"])

        rows.append({
            "Serveur": server,
            "Mesures": len(server_df),
            "Anomalies": nb_anomalies,
            "CPU min (%)": round(server_df["cpu"].min(), 1),
            "CPU moy (%)": round(server_df["cpu"].mean(), 1),
            "CPU max (%)": round(server_df["cpu"].max(), 1),
            "RAM min (%)": round(server_df["memory"].min(), 1),
            "RAM moy (%)": round(server_df["memory"].mean(), 1),
            "RAM max (%)": round(server_df["memory"].max(), 1),
        })

    return pd.DataFrame(rows)


# --- Barre latérale (Paramètres) ---

st.sidebar.title("⚙️ Paramètres")

csv_path = st.sidebar.text_input("Chemin measurements CSV", value=CSV_PATH)
anomalies_path = st.sidebar.text_input("Chemin anomalies CSV", value=ANOMALIES_PATH)

selected_servers = st.sidebar.multiselect(
    "Serveurs à afficher",
    options=SERVERS,
    default=SERVERS
)

nb_points = st.sidebar.slider(
    "Dernières mesures par serveur",
    min_value=5,
    max_value=50,
    value=10
)

st.sidebar.markdown("---")
st.sidebar.markdown(f"**Seuils fixes actifs :**\n- CPU : `> {CPU_THRESHOLD} %`\n- Mémoire : `> {MEMORY_THRESHOLD} %`")

st.sidebar.markdown("---")
auto_refresh = st.sidebar.toggle("Rafraîchissement automatique", value=True)
refresh_rate = st.sidebar.slider("Intervalle (secondes)", min_value=1, max_value=10, value=2)


# --- Corps principal du Dashboard ---

st.title("🖥️ Surveillance des Performances Serveurs")

df = load_csv(csv_path)

if df.empty:
    st.warning(f"Aucune donnée disponible dans '{csv_path}'. Lance run.py ou main.py pour commencer.")
    if auto_refresh:
        time.sleep(refresh_rate)
        st.rerun()
    st.stop()

if "status" not in df.columns:
    df["status"] = "Normal"

if not selected_servers:
    st.info("Sélectionne au moins un serveur dans la barre latérale.")
    st.stop()

df_filtered = df[df["server_id"].isin(selected_servers)]


# --- 1. Cartes KPI bien séparées ---

st.subheader("📊 État actuel des serveurs")

columns = st.columns(len(selected_servers), gap="large")

for index, server in enumerate(selected_servers):
    server_df = df_filtered[df_filtered["server_id"] == server]

    with columns[index]:
        with st.container(border=True):
            st.markdown(f"### 🖥️ {server}")

            if server_df.empty:
                st.info("En attente de données...")
            else:
                latest = server_df.iloc[-1]
                nb_anomalies = len(server_df[server_df["status"] == "Anomalie"])

                # Badge de statut
                if latest["status"] == "Anomalie":
                    st.error("🚨 ANOMALIE")
                else:
                    st.success("✅ NORMAL")

                # Variation par rapport à la mesure précédente
                if len(server_df) >= 2:
                    previous = server_df.iloc[-2]
                    delta_cpu = latest["cpu"] - previous["cpu"]
                    delta_mem = latest["memory"] - previous["memory"]
                else:
                    delta_cpu = 0.0
                    delta_mem = 0.0

                col_cpu, col_mem = st.columns(2)
                col_cpu.metric("CPU", f"{latest['cpu']:.1f} %", f"{delta_cpu:+.1f} %")
                col_mem.metric("Mémoire", f"{latest['memory']:.1f} %", f"{delta_mem:+.1f} %")

                st.caption(f"Mesures reçues : {len(server_df)}  |  Anomalies : {nb_anomalies}")


st.markdown("---")


# --- 2. Graphiques pleine largeur (N dernières mesures + seuils) ---

df_recent = keep_last_measurements(df_filtered, nb_points)

st.subheader(f"📈 Évolution sur les {nb_points} dernières mesures")

fig_cpu = create_line_chart(df_recent, "cpu", "Utilisation CPU (%)", "CPU (%)", CPU_THRESHOLD)
st.plotly_chart(fig_cpu, use_container_width=True)

st.write("")

fig_mem = create_line_chart(df_recent, "memory", "Utilisation Mémoire (%)", "Mémoire (%)", MEMORY_THRESHOLD)
st.plotly_chart(fig_mem, use_container_width=True)


st.markdown("---")


# --- 3. Journal des anomalies (anomalies.csv) ---

st.subheader("🚨 Anomalies détectées (Seuils fixes)")

df_anomalies = load_csv(anomalies_path)

if df_anomalies.empty:
    st.info("Aucune anomalie détectée pour le moment.")
else:
    anomalies_filtered = df_anomalies[df_anomalies["server_id"].isin(selected_servers)].copy()

    if anomalies_filtered.empty:
        st.info("Aucune anomalie pour les serveurs sélectionnés.")
    else:
        total_anomalies = len(anomalies_filtered)
        top_server = anomalies_filtered["server_id"].value_counts().idxmax()

        m1, m2 = st.columns(2)
        m1.metric("Total anomalies", total_anomalies)
        m2.metric("Serveur le plus touché", top_server)

        anomalies_filtered["détails"] = anomalies_filtered["anomalies"].apply(format_anomalies)
        display_cols = ["timestamp", "server_id", "cpu", "memory", "détails"]

        st.dataframe(
            anomalies_filtered[display_cols].sort_values("timestamp", ascending=False).head(20),
            use_container_width=True,
            hide_index=True
        )


# --- 4. Résumé et données brutes ---

with st.expander("📋 Statistiques globales et dernières lignes"):
    summary_df = build_summary_table(df_filtered, selected_servers)
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.markdown("**15 dernières mesures enregistrées :**")
    last_15 = df_filtered.tail(15).sort_values("timestamp", ascending=False)
    st.dataframe(last_15, use_container_width=True, hide_index=True)


# --- 5. Export PDF ---

st.markdown("---")
st.subheader("📄 Export et Rapports")

if st.button("Générer le rapport PDF"):
    pdf_path = generate_pdf_report(df_filtered)
    with open(pdf_path, "rb") as pdf_file:
        st.download_button(
            label="⬇️ Télécharger le rapport PDF",
            data=pdf_file,
            file_name="rapport_serveurs.pdf",
            mime="application/pdf"
        )
    st.success("Rapport PDF prêt au téléchargement.")


# --- Rafraîchissement automatique ---

if auto_refresh:
    time.sleep(refresh_rate)
    st.rerun()