import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

df = pd.read_excel("data/BANK List_03.11.2025.xlsx", header=3)

print("Shape (rows, columns):", df.shape)
print()
print("Column names:", list(df.columns))
print()
print(df.head(10))
print()
print("Fully empty columns:")
print(df.isna().all())
print()
print("Non-null values in Unnamed: 8:")
print(df[df["Unnamed: 8"].notna()][["Organisation", "Unnamed: 8"]])
print()
print("Type flag distribution:")
print(df["Unnamed: 3"].value_counts(dropna=False))

print()
print("Missing Tender/RFP Link count:", df["Tender/RFP Link"].isna().sum())