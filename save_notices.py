import hashlib
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from playwright.sync_api import sync_playwright
from adapters import BANK_ADAPTERS, scrape_bank

load_dotenv()

user = os.environ["POSTGRES_USER"]
password = os.environ["POSTGRES_PASSWORD"]
db = os.environ["POSTGRES_DB"]
port = os.environ.get("POSTGRES_PORT", "5432")

engine = create_engine(f"postgresql+psycopg2://{user}:{password}@127.0.0.1:{port}/{db}")


def compute_hash(bank_name, title, link):
    """Fingerprint a notice so identical (bank, title, link) combos dedupe."""
    raw = f"{bank_name}|{title}|{link}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_bank_id(conn, bank_name):
    result = conn.execute(
        text("SELECT id FROM banks WHERE bank_name = :name"),
        {"name": bank_name}
    ).fetchone()
    if result is None:
        raise ValueError(f"Bank not found in database: {bank_name}")
    return result[0]


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    with engine.connect() as conn:
        for key, adapter in BANK_ADAPTERS.items():
            notices = scrape_bank(page, adapter)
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
            print(f"{adapter['name']}: {len(notices)} scraped, {inserted} new")

    browser.close()