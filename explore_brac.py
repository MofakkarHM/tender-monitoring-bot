from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.goto("https://bracbank.com/en/page/e-tender", timeout=30000)
    page.wait_for_load_state("networkidle")

    rows = page.locator("table tbody tr")
    count = rows.count()
    print(f"Found {count} notice rows on this page")

    for i in range(count):
        row = rows.nth(i)
        cells = row.locator("td")
        serial = cells.nth(0).inner_text()
        title = cells.nth(1).inner_text()
        link = cells.nth(2).locator("a").get_attribute("href")
        print(f"{serial}. {title}")
        print(f"   -> {link}")

    browser.close()