import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    page.goto('http://localhost:8501/?page=auth', wait_until='networkidle')
    time.sleep(2)
    page.screenshot(path='scratch/auth_page_state.png')
    content = page.content()
    print("Page length:", len(content))
    if "Traceback" in content or "Error" in content:
        print("Found error in page!")
        # Print error text if any
        err_divs = page.locator('.stException, [data-testid="stException"]').all_text_contents()
        print("Exceptions:", err_divs)
    browser.close()
