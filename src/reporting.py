import os
import smtplib
from datetime import datetime
from email.message import EmailMessage

import pandas as pd
from fpdf import FPDF


def export_events_csv(events, output_path="reports/events_log.csv"):
    """Exporte une liste d'événements (dictionnaires) dans un fichier CSV."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if not events:
        columns = ["timestamp", "server_id", "event_type", "details"]
        df_events = pd.DataFrame(columns=columns)
    else:
        df_events = pd.DataFrame(events)

    df_events.to_csv(output_path, index=False, encoding="utf-8")
    return output_path


def generate_pdf_report(df, events=None, output_path="reports/rapport_serveurs.pdf"):
    """Génère un rapport PDF clair avec les statistiques par serveur et les événements."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    pdf = FPDF()
    pdf.add_page()

    # Titre du rapport
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Rapport de Surveillance des Serveurs", ln=True, align="C")

    pdf.set_font("Helvetica", "", 10)
    date_str = datetime.now().strftime("%d/%m/%Y a %H:%M:%S")
    pdf.cell(0, 8, f"Genere le : {date_str}", ln=True, align="C")
    pdf.ln(6)

    # Section 1 : Résumé des performances
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Statistiques par serveur", ln=True)
    pdf.ln(2)

    # En-têtes du tableau
    headers = ["Serveur", "Mesures", "CPU Moy (%)", "CPU Max (%)", "RAM Moy (%)", "RAM Max (%)"]
    widths = [32, 24, 33, 33, 33, 33]

    pdf.set_font("Helvetica", "B", 10)
    for title, width in zip(headers, widths):
        pdf.cell(width, 8, title, border=1, align="C")
    pdf.ln()

    # Lignes du tableau
    pdf.set_font("Helvetica", "", 10)
    for server in sorted(df["server_id"].unique()):
        server_df = df[df["server_id"] == server]
        row_values = [
            str(server),
            str(len(server_df)),
            f"{server_df['cpu'].mean():.1f}",
            f"{server_df['cpu'].max():.1f}",
            f"{server_df['memory'].mean():.1f}",
            f"{server_df['memory'].max():.1f}",
        ]
        for value, width in zip(row_values, widths):
            pdf.cell(width, 8, value, border=1, align="C")
        pdf.ln()

    pdf.ln(8)

    # Section 2 : Journal des événements / incidents (optionnel pour l'instant)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Journal des evenements", ln=True)
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 10)
    if not events:
        pdf.cell(0, 8, "Aucun incident ou evenement enregistre pour le moment.", ln=True)
    else:
        for event in events:
            line = (
                f"- [{event.get('timestamp', '')}] "
                f"{event.get('server_id', '')} | "
                f"{event.get('event_type', '')} : {event.get('details', '')}"
            )
            pdf.multi_cell(0, 7, line)

    pdf.output(output_path)
    return output_path


def send_email_report(
    smtp_host,
    smtp_port,
    sender_email,
    sender_password,
    recipient_email,
    subject,
    body,
    attachment_path=None,
):
    """Envoie un e-mail via SMTP avec une pièce jointe optionnelle (ex: rapport PDF)."""
    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.set_content(body)

    # Ajout de la pièce jointe si le fichier existe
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

    # Connexion et envoi sécurisé (STARTTLS)
    with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)