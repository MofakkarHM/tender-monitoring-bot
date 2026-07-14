from playwright.sync_api import sync_playwright
import sys

def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <url>")
        sys.exit(1)
        
    url = sys.argv[1]
    print(f"Analyzing {url}...")
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        try:
            page.goto(url, timeout=30000)
            page.wait_for_load_state("networkidle")
            
            tables = page.locator("table")
            print(f"Found {tables.count()} tables.")
            for i in range(tables.count()):
                print(f"\n--- Table {i} ---")
                rows = tables.nth(i).locator("tr")
                print(f"Rows: {rows.count()}")
                
                # Check up to 3 rows
                for r in range(min(3, rows.count())):
                    cells = rows.nth(r).locator("td")
                    if cells.count() == 0:
                        cells = rows.nth(r).locator("th")
                    print(f"  Row {r} cells: {cells.count()}")
                    for j in range(cells.count()):
                        text = cells.nth(j).inner_text().strip().replace('\n', ' ')[:100]
                        a = cells.nth(j).locator("a")
                        link = a.first.get_attribute("href") if a.count() > 0 else ""
                        print(f"    Cell {j}: text='{text}', link='{link}'")
                        
            # If no tables, look for typical list items with links
            if tables.count() == 0:
                print("\nNo tables found. Searching for links containing 'tender' or 'notice'...")
                links = page.locator("a")
                for i in range(links.count()):
                    try:
                        text = links.nth(i).inner_text().strip()
                        href = links.nth(i).get_attribute("href")
                        if text and href and ('tender' in text.lower() or 'notice' in text.lower()):
                            print(f"Link {i}: '{text}' -> {href}")
                    except Exception:
                        pass
        except Exception as e:
            print(f"Error: {e}")
        finally:
            b.close()

if __name__ == "__main__":
    main()
