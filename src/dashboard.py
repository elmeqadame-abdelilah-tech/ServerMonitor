import os
import time
import pandas as pd
import plotly.express as px
import streamlit as st
from reporting import generate_pdf_report

# --- Configuration générale ---
st.set_page_config(
    page_title="Monitoring Serveurs",
    page_icon="🖥️",
    layout="wide"
)

CSV_PATH = "data/measurements.csv"
SERVERS = ["Server_1", "Server_2", "Server_3"]


# --- Fonctions utilitaires ---

def load_data(file_path):
    """Charge le fichier CSV et trie les mesures par date."""
    if not os.path.exists(file_path):
        return pd.DataFrame()

    df = pd.read_csv(file_path)

    if df.empty:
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
        last_rows = server_df.tail(nb_points)
        parts.append(last_rows)

    return pd.concat(parts)


def create_line_chart(df, column_name, title, y_label):
    """Crée un graphique linéaire grand format et facile à lire."""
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

    # Rendre les lignes et les points plus visibles
    fig.update_traces(line=dict(width=3), marker=dict(size=8))
    fig.update_layout(
        xaxis_title="Heure",
        yaxis_title=y_label,
        legend_title="Serveur",
        hovermode="x unified"
    )
    return fig


def build_summary_table(df, selected_servers):
    """Construit un tableau simple de statistiques (min, moyenne, max)."""
    rows = []

    for server in selected_servers:
        server_df = df[df["server_id"] == server]
        if server_df.empty:
            continue

        rows.append({
            "Serveur": server,
            "Mesures": len(server_df),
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

csv_path = st.sidebar.text_input("Chemin du CSV", value=CSV_PATH)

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
auto_refresh = st.sidebar.toggle("Rafraîchissement automatique", value=False)
refresh_rate = st.sidebar.slider("Intervalle (secondes)", min_value=1, max_value=10, value=2)


# --- Corps principal du Dashboard ---

st.title("🖥️ Surveillance des Performances Serveurs")

df = load_data(csv_path)

if df.empty:
    st.warning(f"Aucune donnée disponible dans '{csv_path}'. Lance main.py pour commencer.")
    if auto_refresh:
        time.sleep(refresh_rate)
        st.rerun()
    st.stop()

if not selected_servers:
    st.info("Sélectionne au moins un serveur dans la barre latérale.")
    st.stop()

# Filtrer sur les serveurs choisis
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

                # Calcul de la variation par rapport à la mesure précédente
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

                st.caption(f"Total reçu : {len(server_df)} mesures")


st.markdown("---")


# --- 2. Graphiques pleine largeur (N dernières mesures) ---

df_recent = keep_last_measurements(df_filtered, nb_points)

st.subheader(f"📈 Évolution sur les {nb_points} dernières mesures")

fig_cpu = create_line_chart(df_recent, "cpu", "Utilisation CPU (%)", "CPU (%)")
st.plotly_chart(fig_cpu, use_container_width=True)

st.write("")  # Petit espace vertical entre les deux graphiques

fig_mem = create_line_chart(df_recent, "memory", "Utilisation Mémoire (%)", "Mémoire (%)")
st.plotly_chart(fig_mem, use_container_width=True)


# --- 3. Résumé et données brutes ---

with st.expander("📋 Statistiques globales et dernières lignes"):
    summary_df = build_summary_table(df_filtered, selected_servers)
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.markdown("**15 dernières mesures enregistrées :**")
    last_15 = df_filtered.tail(15).sort_values("timestamp", ascending=False)
    st.dataframe(last_15, use_container_width=True, hide_index=True)


# --- 4. Export du rapport PDF ---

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