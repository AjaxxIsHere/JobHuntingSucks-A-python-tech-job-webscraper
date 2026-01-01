from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

def save_html(url, filename):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080}
        )
        page = context.new_page()
        Stealth().apply_stealth_sync(page)
        
        print(f"Fetching {url}...")
        try:
            page.goto(url, timeout=60000)
            page.wait_for_timeout(5000) # Just wait 5s instead of networkidle
            content = page.content()
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Saved to {filename}")
        except Exception as e:
            print(f"Error fetching {url}: {e}")
        finally:
            browser.close()

# URLs to inspect
# Dubizzle: Search for "Software Engineer" in UAE
save_html("https://dubai.dubizzle.com/jobs/software-engineering/?keywords=software+engineer", "dubizzle.html")

# Foundit Gulf
save_html("https://www.founditgulf.com/search/software-engineer-jobs-in-uae", "foundit.html")

# GulfTalent - Skipping due to Access Denied
save_html("https://www.gulftalent.com/uae/jobs/title/software-engineer", "gulftalent.html")
