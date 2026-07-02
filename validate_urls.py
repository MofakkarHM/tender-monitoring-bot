import pandas as pd
import requests
import time

df = pd.read_csv("data/banks_clean.csv")
to_check = df[df["status"] == "in_scope"].copy()

def categorize(status_code, error):
    if status_code == 200:
        return "live"
    if error and "CERTIFICATE_VERIFY_FAILED" in error:
        return "ssl_error"
    if status_code in (403, 406):
        return "blocked_bot"
    if status_code == 404:
        return "dead_link"
    return "connection_error"

http_status_list = []
url_status_list = []

for _, row in to_check.iterrows():
    url = row["tender_link_raw"]
    try:
        resp = requests.get(url, timeout=10, allow_redirects=True,
                             headers={"User-Agent": "Mozilla/5.0"})
        http_status_list.append(resp.status_code)
        url_status_list.append(categorize(resp.status_code, None))
    except requests.exceptions.RequestException as e:
        http_status_list.append(None)
        url_status_list.append(categorize(None, str(e)))
    time.sleep(1)

to_check["http_status"] = http_status_list
to_check["url_status"] = url_status_list

print(to_check["url_status"].value_counts())

df = df.merge(to_check[["bank_name", "http_status", "url_status"]], on="bank_name", how="left")
df.to_csv("data/banks_validated.csv", index=False)
print("\nSaved to data/banks_validated.csv")