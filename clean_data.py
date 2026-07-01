import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

df = pd.read_excel("data/BANK List_03.11.2025.xlsx", header=3)

df = df.rename(columns={
    "Unnamed: 0": "serial",
    "Organisation": "bank_name",
    "Web Link": "homepage_url",
    "Unnamed: 3": "type_flag",
    "Tender/RFP Link": "tender_link_raw",
})

df = df.drop(columns=["Unnamed: 5", "Unnamed: 6", "Unnamed: 7", "Unnamed: 8"])

def classify(row):
    flag = row["type_flag"]
    name = row["bank_name"]

    if isinstance(name, str) and "Bangladesh Bank" in name:
        return "out_of_scope"

    if pd.isna(flag):
        return "needs_review"  
    if flag == "x":
        return "out_of_scope"
    if flag in ("T", "RFP", "RFQ", "Notice"):
        return "in_scope"
    return "needs_review"  

df["status"] = df.apply(classify, axis=1)

def has_valid_url(value):
    return isinstance(value, str) and value.strip().lower().startswith("http")

df["has_link"] = df["tender_link_raw"].apply(has_valid_url)

def refine_status(row):
    if row["status"] == "in_scope" and not row["has_link"]:
        return "needs_review"
    return row["status"]

df["status"] = df.apply(refine_status, axis=1)

print(df["status"].value_counts())
print()
print("In-scope banks missing a real URL (now needs_review):")
print(df[(df["status"] == "needs_review") & (df["has_link"] == False)][["bank_name", "type_flag", "tender_link_raw"]])

df.to_csv("data/banks_clean.csv", index=False)
print()
print("Saved cleaned table to data/banks_clean.csv")