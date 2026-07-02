import pandas as pd

df = pd.read_csv("data/banks_validated.csv")

pilot_banks = ["BRAC Bank PLC", "BASIC Bank Limited", "Janata Bank PLC"]

df["pilot"] = df["bank_name"].isin(pilot_banks)

df.to_csv("data/banks_validated.csv", index=False)
print(df[df["pilot"]][["bank_name", "tender_link_raw", "url_status"]])