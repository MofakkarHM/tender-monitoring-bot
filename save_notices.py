import hashlib
import logging
import os
import time
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from playwright.sync_api import sync_playwright
from adapters import BANK_ADAPTERS, scrape_bank
from urllib.parse import urlparse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()

user = os.environ["POSTGRES_USER"]
password = os.environ["POSTGRES_PASSWORD"]
db = os.environ["POSTGRES_DB"]
port = os.environ.get("POSTGRES_PORT", "5432")

host = os.environ.get("POSTGRES_HOST", "127.0.0.1")
engine = create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}")

MAX_RETRIES = 3
BASE_BACKOFF_SECONDS = 2
INTER_BANK_DELAY_SECONDS = 3

def normalize_url(url):
    parsed = urlparse(url)
    normalized_path = parsed.path.rstrip("/")
    return f"{parsed.netloc.lower()}{normalized_path}{('?' + parsed.query) if parsed.query else ''}"

def compute_hash(bank_name, title, link):
    normalized_link = normalize_url(link)
    raw = f"{bank_name}|{title}|{normalized_link}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_bank_id(conn, bank_name):
    result = conn.execute(
        text("SELECT id FROM banks WHERE bank_name = :name"),
        {"name": bank_name}
    ).fetchone()
    if result is None:
        raise ValueError(f"Bank not found in database: {bank_name}")
    return result[0]


def scrape_with_retries(browser, adapter):
    """Try scraping a bank up to MAX_RETRIES times, using a fresh page for each attempt."""
    for attempt in range(1, MAX_RETRIES + 1):
        page = browser.new_page()
        try:
            return scrape_bank(page, adapter)
        except PermissionError:
            raise
        except Exception as e:
            logger.warning(
                f"{adapter['name']}: attempt {attempt}/{MAX_RETRIES} failed - {e}"
            )
            if attempt < MAX_RETRIES:
                wait = BASE_BACKOFF_SECONDS * attempt
                time.sleep(wait)
        finally:
            page.close()
    raise RuntimeError(f"{adapter['name']}: all {MAX_RETRIES} attempts failed")


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])

    any_bank_succeeded = False

    with engine.connect() as conn:
        for key, adapter in BANK_ADAPTERS.items():
            try:
                notices = scrape_with_retries(browser, adapter)
                if len(notices) == 0:
                    logger.warning(
                        f"{adapter['name']}: 0 notices found - possible layout change, selector may need review"
                    )

                bank_id = get_bank_id(conn, adapter["name"])
                inserted = 0
                for n in notices:
                    content_hash = compute_hash(n["bank_name"], n["title"], n["link"])
                    result = conn.execute(
                        text("""
                            INSERT INTO tender_notices (bank_id, title, source_url, content_hash)
                            VALUES (:bank_id, :title, :source_url, :content_hash)
                            ON CONFLICT (content_hash) DO NOTHING
                        """),
                        {
                            "bank_id": bank_id,
                            "title": n["title"],
                            "source_url": n["link"],
                            "content_hash": content_hash,
                        }
                    )
                    if result.rowcount > 0:
                        inserted += 1

                conn.commit()
                any_bank_succeeded = True
                logger.info(f"{adapter['name']}: {len(notices)} scraped, {inserted} new")

            except Exception as e:
                logger.error(f"Skipping {adapter['name']} - {e}")
                conn.rollback()

            finally:
                # Be polite to bank servers - pause between banks regardless
                # of whether this one succeeded or failed.
                time.sleep(INTER_BANK_DELAY_SECONDS)
            
    browser.close()

if not any_bank_succeeded:
    logger.error("All banks failed - exiting with failure status.")
    raise SystemExit(1)