# Tender Monitoring Bot

Automated pipeline that monitors tender/RFP notice pages of scheduled banks in Bangladesh, detects newly published notices, stores them in PostgreSQL, and sends email notifications — orchestrated end-to-end with Apache Airflow.

This is an internship project: a self-contained, production-shaped slice covering web scraping, database design, orchestration, and notification, built as a 3-bank pilot before scaling to the full list of ~62 banks.

---

## Architecture

```
Scrape (Playwright) → Deduplicate (content hash) → Store (PostgreSQL) → Notify (email via MailHog)
```

- **Scraping** — Per-bank adapter pattern (`adapters.py`). Each bank has its own small config (URL, CSS row/column selectors), since site structures differ significantly (different table layouts, one bank even has a broken/fake header row). One shared function (`scrape_bank()`) handles every bank using its config — adding a new bank means adding a config entry, not writing new scraping logic.
- **Resilience** — Retries with backoff on page-load failures, per-bank failure isolation (one bank failing doesn't stop the others), and explicit warnings when a bank returns zero notices (likely a layout change, not silently treated as "nothing new").
- **Storage** — PostgreSQL, two tables:
  - `banks` — cleaned reference data (name, homepage, tender URL, scope status)
  - `tender_notices` — scraped notices, deduplicated via a SHA-256 hash of (bank + title + link), enforced as a `UNIQUE` database constraint so re-running the pipeline never creates duplicates
- **Orchestration** — Apache Airflow, running locally via Docker Compose (not Astronomer/Astro). One DAG (`tender_monitoring_pipeline`), scheduled every 3 hours, with two ordered tasks:
  1. `scrape_and_store_notices` — runs the scraper, saves new notices
  2. `send_notifications` — runs only if task 1 succeeds; emails a digest of anything new
- **Notifications** — One digest email per run (not one email per notice), listing bank name, title, and link for every new notice. Sent via MailHog, a local test SMTP server — no real email provider or recipient list is used at this stage.

---

## Project structure

```
tender-monitoring-bot/
├── data/                        # Raw and cleaned bank spreadsheet data
├── explore_data.py               # Milestone 1: raw data exploration
├── clean_data.py                 # Milestone 2: cleaning + scope classification
├── validate_urls.py               # Milestone 3: URL liveness checks
├── mark_pilot.py                 # Marks the 3 pilot banks in the cleaned data
├── schema.sql                    # `banks` table DDL
├── schema_notices.sql             # `tender_notices` table DDL
├── load_to_db.py                  # Loads cleaned bank data into Postgres
├── adapters.py                    # Per-bank scraping configs + shared scrape function
├── save_notices.py                # Scrape → dedupe → store, with retries/logging
├── send_notifications.py          # Queries unnotified records, sends digest email
├── docker-compose.yml             # Project's own Postgres + MailHog stack
├── requirements.txt                # Python dependencies (regenerate via `pip freeze`)
├── .env                          # Local secrets (NOT committed — see Setup)
└── airflow/
    ├── docker-compose.yaml        # Airflow's own stack (webserver, scheduler, etc.)
    ├── Dockerfile                 # Custom Airflow image with Playwright + Chromium
    ├── requirements.txt            # Copy of root requirements, used by the Dockerfile
    ├── .env                       # Airflow-specific env vars (NOT committed)
    └── dags/
        └── tender_pipeline_dag.py  # The actual Airflow DAG
```

---

## Setup — from a fresh clone

### Prerequisites

- Python 3.11+
- Docker Desktop, with at least ~6-8GB memory allocated (Settings → Resources)
- Git

### 1. Clone and set up the Python environment

```powershell
git clone <repo-url>
cd tender-monitoring-bot
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

### 2. Create your local `.env` (project root)

This file is never committed — create it yourself:

```
POSTGRES_USER=bot_user
POSTGRES_PASSWORD=bot_password
POSTGRES_DB=tender_monitoring
POSTGRES_PORT=5433
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
```

### 3. Start the project's own stack (Postgres + MailHog)

```powershell
docker network create shared_net
docker compose up -d
```

Load the schema and cleaned bank data:

```powershell
docker exec -i tender_bot_postgres psql -U bot_user -d tender_monitoring < schema.sql
docker exec -i tender_bot_postgres psql -U bot_user -d tender_monitoring < schema_notices.sql
python load_to_db.py
```

### 4. Start Airflow

```powershell
cd airflow
```

Create `airflow/.env`:

```
AIRFLOW_UID=50000
```

Build and start:

```powershell
docker compose build
docker compose up airflow-init
docker compose up -d
```

Visit `http://localhost:8080` (login: `airflow` / `airflow`). The DAG `tender_monitoring_pipeline` should appear, paused by default — unpause it to let it run on schedule, or trigger it manually to test immediately.

### 5. Check results

- **Database**: `docker exec -it tender_bot_postgres psql -U bot_user -d tender_monitoring -c "SELECT * FROM tender_notices;"`
- **Emails**: `http://localhost:8025` (MailHog dashboard)
- **Pipeline runs**: Airflow UI, DAG's Grid/Graph view

---

## How to add a new bank

1. Open the bank's tender/notice page in a browser, right-click a notice row → Inspect, and identify:
   - The CSS selector for each notice row (e.g. `table.some-class tbody tr`)
   - Which column (by index) holds the title
   - Which column holds the document link
2. Add a new entry to `BANK_ADAPTERS` in `adapters.py`:
   ```python
   "new_bank_key": {
       "name": "Full Bank Name",
       "url": "https://example-bank.com/tenders",
       "row_selector": "table.tenders tbody tr",
       "title_cell_index": 0,
       "link_cell_index": 3,
   },
   ```
3. Add a corresponding row to the `banks` table (via `data/banks_validated.csv` + `load_to_db.py`, or a direct `INSERT`), so the scraper can look up a matching `bank_id`.
4. Run `python save_notices.py` manually first to confirm the new bank scrapes correctly before relying on the scheduled DAG.

No changes to the shared scraping logic, database schema, or DAG are needed — this is the point of the adapter pattern.

---

## Known limitations

- **~28 of 65 banks are marked `needs_review`**, not yet resolved: 18 have no type flag in the source spreadsheet at all (ambiguous — confirmed with CTO to hold as `needs_review` rather than guess), and ~10 more have a type flag but only link text instead of a real URL (require manual lookup).
- **Bangladesh Bank is marked `out_of_scope`** — its tender page serves a CAPTCHA to automated browsers. Confirmed as an isolated case (4 other banks tested cleanly), not a site-wide pattern.
- **Several `.gov.bd`-style banks fail with SSL certificate errors** under plain HTTP validation (Milestone 3) — likely fixable via Playwright's browser-based fetching, but not yet re-tested; currently still counted as `in_scope` pending that check.
- **Pagination is not yet implemented** — the scraper only reads the first page of each bank's tender listing. BRAC Bank alone has 23 pages of historical notices; only the most recent page is currently captured.
- **Document downloading is not yet implemented** — notices are stored with a link to the source document, but the file itself is not yet downloaded to disk (per the brief's recommendation to store files on disk with the path recorded in the DB).
- **Scaled only to 3 pilot banks so far** (BRAC, BASIC, Janata), per explicit instruction to prove the pipeline end-to-end before expanding to the full ~62-bank list.
- **Email notifications use MailHog** (a local test inbox) — no real recipient list or production SMTP provider is configured, per project scope.
- **Airflow's `docker-compose.yaml` and this project's `docker-compose.yml` are two separate Compose stacks**, joined via a manually-created external Docker network (`shared_net`) so containers in each stack can reach each other by name. If containers can't resolve each other, confirm both are attached: `docker network inspect shared_net`.
- **Docker Desktop's default port 5432 can conflict with a locally-installed Postgres** — this project's Postgres is deliberately mapped to host port `5433` to avoid that; if setting this up on a new machine, check `docker ps` shows the expected port mapping before assuming a connection failure is a code bug.
