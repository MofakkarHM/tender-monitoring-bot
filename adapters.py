from playwright.sync_api import sync_playwright
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
import logging
logger = logging.getLogger(__name__)

BANK_ADAPTERS = {
    "brac": {
        "name": "BRAC Bank PLC",
        "url": "https://bracbank.com/en/page/e-tender",
        "row_selector": "table tbody tr",
        "title_cell_index": 1,
        "link_cell_index": 2,
    },
    "basic": {
        "name": "BASIC Bank Limited",
        "url": "https://www.basicbanklimited.com/en/tenders-page?search=&page=1",
        "row_selector": "table.bsic-noc-tbl tbody tr",
        "title_cell_index": 0,
        "link_cell_index": 4,
    },
    "janata": {
        "name": "Janata Bank PLC",
        "url": "https://www.jb.com.bd/home/tender",
        "row_selector": "table#dataTable tbody tr",
        "title_cell_index": 1,
        "link_cell_index": 4,
    },
}


def is_allowed_by_robots(url, user_agent="TenderMonitoringBot"):
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        parser.read()
    except Exception as e:
        logger.info(f"Could not fetch/parse robots.txt for {robots_url} - proceeding: {e}")
        return True

    return parser.can_fetch(user_agent, url)

def scrape_bank(page, adapter):
    """Scrape one bank's tender page using its adapter config. Returns a list of dicts."""
    if not is_allowed_by_robots(adapter["url"]):
        raise PermissionError(
            f"robots.txt disallows scraping {adapter['url']} - skipping per site policy."
        )

    page.goto(adapter["url"], timeout=30000)
    page.wait_for_load_state("networkidle")

    rows = page.locator(adapter["row_selector"])
    count = rows.count()

    notices = []
    for i in range(count):
        row = rows.nth(i)
        cells = row.locator("td")

        if cells.count() <= adapter["link_cell_index"]:
            continue

        link_locator = cells.nth(adapter["link_cell_index"]).locator("a")
        if link_locator.count() == 0:
            continue

        title = cells.nth(adapter["title_cell_index"]).inner_text().strip()
        link = link_locator.first.get_attribute("href")

        notices.append({
            "bank_name": adapter["name"],
            "title": title,
            "link": link,
        })

    return notices

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for key, adapter in BANK_ADAPTERS.items():
            print(f"\n--- {adapter['name']} ---")
            notices = scrape_bank(page, adapter)
            print(f"Found {len(notices)} notices")
            for n in notices[:3]:
                print(f"  {n['title'][:70]}")
                print(f"    -> {n['link']}")

        browser.close()