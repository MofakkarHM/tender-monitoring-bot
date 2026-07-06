import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

user = os.environ["POSTGRES_USER"]
password = os.environ["POSTGRES_PASSWORD"]
db = os.environ["POSTGRES_DB"]
port = os.environ.get("POSTGRES_PORT", "5433")
host = os.environ.get("POSTGRES_HOST", "127.0.0.1")

SMTP_HOST = os.environ.get("SMTP_HOST", "127.0.0.1")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "1025"))

engine = create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}")


def build_email_body(notices):
    lines = ["New tender notices found:\n"]
    for n in notices:
        lines.append(f"Bank: {n.bank_name}")
        lines.append(f"Title: {n.title}")
        lines.append(f"Link: {n.source_url}")
        lines.append("")  # blank line between entries
    return "\n".join(lines)


def send_email(body, recipient="test@example.com"):
    msg = MIMEMultipart()
    msg["From"] = "tender-bot@localhost"
    msg["To"] = recipient
    msg["Subject"] = "New Tender Notices"
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.send_message(msg)


with engine.connect() as conn:
    result = conn.execute(
        text("""
            SELECT t.id, t.title, t.source_url, b.bank_name
            FROM tender_notices t
            JOIN banks b ON t.bank_id = b.id
            WHERE t.notified = FALSE
        """)
    )
    notices = result.fetchall()

    if not notices:
        print("No new notices to notify about.")
    else:
        body = build_email_body(notices)
        send_email(body)

        ids = [n.id for n in notices]
        conn.execute(
            text("UPDATE tender_notices SET notified = TRUE WHERE id = ANY(:ids)"),
            {"ids": ids}
        )
        conn.commit()
        print(f"Sent notification for {len(notices)} notices, marked as notified.")