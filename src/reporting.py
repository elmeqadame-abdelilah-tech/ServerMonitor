import os
import smtplib
from datetime import datetime
from email.message import EmailMessage

import pandas as pd
from fpdf import FPDF


# --- Petites fonctions de formatage ---

def clean_text(text):
    """Évite les erreurs d'encodage PDF sur les caractères spéciaux."""
    return str(text).encode("latin-1", "replace").decode("latin-1")


def format_date(value, default="En cours"):
    """Affiche une date lisible sans les microsecondes."""
    if pd.isna(value) or str(value).strip() in ["", "None", "nan", "NaT"]:
        return default

    dt = pd.to_datetime(value, errors="coerce")
    if pd.isna(dt):
        return str(value)[:19]

    return dt.strftime("%d/%m/%Y %H:%M:%S")


def format_duration(value):
    """Affiche la durée en secondes (ou 'En cours')."""
    if pd.isna(value) or str(value).strip() in ["", "None", "nan"]:
        return "En cours"

    try:
        return f"{float(value):.1f} s"
    except (ValueError, TypeError):
        return str(value)


def format_status(value):
    """Uniformise l'état affiché dans le tableau."""
    text = str(value).strip().lower()
    if text == "open":
        return "Ouvert"
    if text == "closed":
        return "Clôturé"
    return str(value).strip() or "Inconnu"


def draw_table_header(pdf, headers, widths, font_size=9):
    """Dessine la ligne d'en-tête d'un tableau PDF."""
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", font_size)

    for title, width in zip(headers, widths):
        pdf.cell(width, 8, clean_text(title), border=1, align="C", fill=True)
    pdf.ln()


# --- Génération des fichiers ---

def generate_pdf_report(df, incidents_df=None, output_path="reports/rapport_serveurs.pdf"):
    """Génère un rapport PDF clair : stats par serveur et tableau des incidents."""
    folder = os.path.dirname(output_path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    pdf = FPDF()
    pdf.add_page()

    # Titre du rapport
    pdf.set_fill_color(17, 24, 39)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 12, clean_text("Rapport de Surveillance des Serveurs"), ln=True, align="C", fill=True)

    pdf.set_fill_color(226, 232, 240)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "", 9)
    now_str = datetime.now().strftime("%d/%m/%Y à %H:%M:%S")
    pdf.cell(0, 7, clean_text(f"Généré le {now_str}"), ln=True, align="C", fill=True)
    pdf.ln(6)

    # Section 1 : Statistiques par serveur
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, clean_text("1. Statistiques par serveur"), ln=True)
    pdf.ln(1)

    stat_headers = ["Serveur", "Mesures", "Anomalies", "CPU moy (%)", "CPU max (%)", "RAM moy (%)", "RAM max (%)"]
    stat_widths = [30, 22, 24, 28, 28, 29, 29]
    draw_table_header(pdf, stat_headers, stat_widths, font_size=9)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)

    if not df.empty:
        for index, server in enumerate(sorted(df["server_id"].unique())):
            server_df = df[df["server_id"] == server]
            nb_anom = len(server_df[server_df["status"] == "Anomalie"]) if "status" in server_df.columns else 0

            # Fond gris très léger une ligne sur deux
            fill_row = (index % 2 == 1)
            pdf.set_fill_color(245, 247, 250)

            values = [
                server,
                len(server_df),
                nb_anom,
                f"{server_df['cpu'].mean():.1f}",
                f"{server_df['cpu'].max():.1f}",
                f"{server_df['memory'].mean():.1f}",
                f"{server_df['memory'].max():.1f}",
            ]
            for val, width in zip(values, stat_widths):
                pdf.cell(width, 8, clean_text(val), border=1, align="C", fill=fill_row)
            pdf.ln()

    pdf.ln(8)

    # Section 2 : Journal des incidents (du plus ancien au plus récent)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, clean_text("2. Journal des incidents"), ln=True)

    pdf.set_text_color(100, 116, 139)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(0, 6, clean_text("Classés du plus ancien au plus récent"), ln=True)
    pdf.ln(2)

    if incidents_df is None or incidents_df.empty:
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 8, clean_text("Aucun incident enregistré pour le moment."), ln=True)
    else:
        # Tri chronologique : du plus ancien au plus récent
        incidents = incidents_df.copy()
        incidents["_sort_date"] = pd.to_datetime(incidents["start_time"], errors="coerce")
        incidents = incidents.sort_values("_sort_date", ascending=True, na_position="last")

        inc_headers = ["ID", "Serveur", "Début", "Fin", "Durée", "Manq.", "État"]
        inc_widths = [14, 26, 38, 38, 24, 18, 32]
        draw_table_header(pdf, inc_headers, inc_widths, font_size=8)

        for index, (_, row) in enumerate(incidents.iterrows()):
            fill_row = (index % 2 == 1)
            pdf.set_fill_color(245, 247, 250)
            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Helvetica", "", 8)

            missing_val = pd.to_numeric(row.get("missing_measurements"), errors="coerce")
            missing_text = "0" if pd.isna(missing_val) else str(int(missing_val))

            state = format_status(row.get("status", ""))

            row_values = [
                f"#{row.get('incident_id', '')}",
                str(row.get("server_id", "")),
                format_date(row.get("start_time"), default="-"),
                format_date(row.get("end_time"), default="En cours"),
                format_duration(row.get("duration")),
                missing_text,
            ]

            for val, width in zip(row_values, inc_widths[:-1]):
                pdf.cell(width, 8, clean_text(val), border=1, align="C", fill=fill_row)

            # Couleur simple sur la colonne État
            if state == "Ouvert":
                pdf.set_text_color(185, 28, 28)   # Rouge
                pdf.set_font("Helvetica", "B", 8)
            elif state == "Clôturé":
                pdf.set_text_color(21, 128, 61)   # Vert
                pdf.set_font("Helvetica", "B", 8)

            pdf.cell(inc_widths[-1], 8, clean_text(state), border=1, align="C", fill=fill_row)
            pdf.ln()

    pdf.output(output_path)
    return output_path


def send_email_report(
    smtp_host,
    smtp_port,
    smtp_user,
    smtp_password,
    sender_email,
    recipient_email,
    subject,
    body,
    attachment_path=None,
    use_tls=False,
):
    """Envoie un e-mail via SMTP (compatible Mailpit local et serveurs TLS/auth)."""
    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.set_content(body)

    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as file:
            file_data = file.read()
            file_name = os.path.basename(attachment_path)

        msg.add_attachment(
            file_data,
            maintype="application",
            subtype="octet-stream",
            filename=file_name,
        )

    with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
        if use_tls:
            server.starttls()
        if smtp_user and smtp_password:
            server.login(smtp_user, smtp_password)
        server.send_message(msg)