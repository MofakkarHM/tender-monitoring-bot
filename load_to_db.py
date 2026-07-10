import argparse
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy import text

parser = argparse.ArgumentParser(
    description="Reload the banks table from data/banks_validated.csv. "
                 "WARNING: this permanently deletes all scraped tender_notices data too."
)
parser.add_argument(
    "--confirm",
    action="store_true",
    help="Required flag to actually run this destructive operation.",
)
args = parser.parse_args()

if not args.confirm:
    print("This script will PERMANENTLY DELETE all data in 'banks' and 'tender_notices'.")
    print("This includes all scraped notice history, not just bank reference data.")
    print("Re-run with --confirm to proceed: python load_to_db.py --confirm")
    raise SystemExit(1)

load_dotenv()

user = os.environ["POSTGRES_USER"]
password = os.environ["POSTGRES_PASSWORD"]
db = os.environ["POSTGRES_DB"]
port = os.environ.get("POSTGRES_PORT", "5432")

engine = create_engine(f"postgresql+psycopg2://{user}:{password}@127.0.0.1:{port}/{db}")

df = pd.read_csv("data/banks_validated.csv")

df_to_load = df[["serial", "bank_name", "homepage_url", "type_flag", "tender_link_raw", "status"]].copy()
df_to_load["tender_url"] = None
df_to_load["is_pilot"] = df["pilot"] if "pilot" in df.columns else False

print("Confirmed - truncating banks and tender_notices tables...")
with engine.connect() as conn:
    conn.execute(text("TRUNCATE TABLE tender_notices, banks RESTART IDENTITY CASCADE"))
    conn.commit()

df_to_load.to_sql("banks", engine, if_exists="append", index=False)

print(f"Loaded {len(df_to_load)} rows into banks table")