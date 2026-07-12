import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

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
        lines.append("")
    return "\n".join(lines)


def send_email(body, recipient="test@example.com"):
    msg = MIMEMultipart()
    msg["From"] = "tender-bot@localhost"
    msg["To"] = recipient
    msg["Subject"] = "New Tender Notices"
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.send_message(msg)


def main():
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
            logger.info("No new notices to notify about.")
            return

        ids = [n.id for n in notices]

        body = build_email_body(notices)
        send_email(body)
        logger.info(f"Email sent for {len(notices)} notices (IDs: {ids}).")

        try:
            conn.execute(
                text("UPDATE tender_notices SET notified = TRUE WHERE id = ANY(:ids)"),
                {"ids": ids}
            )
            conn.commit()
            logger.info(f"Marked {len(notices)} notices as notified.")
        except Exception as e:
            logger.error(
                f"Email was sent for notice IDs {ids}, but marking them as "
                f"notified FAILED - these will be re-sent next run: {e}"
            )
            raise


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"send_notifications.py failed: {e}")
        raise SystemExit(1)