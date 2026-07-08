import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy import text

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

with engine.connect() as conn:
    conn.execute(text("TRUNCATE TABLE tender_notices, banks RESTART IDENTITY CASCADE"))
    conn.commit()

df_to_load.to_sql("banks", engine, if_exists="append", index=False)

print(f"Loaded {len(df_to_load)} rows into banks table")