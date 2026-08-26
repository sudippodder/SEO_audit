import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    page.goto('http://localhost:8501/?page=auth', wait_until='networkidle')
    time.sleep(2)
    page.screenshot(path='scratch/auth_page_debug.png')
    print('Current page title:', page.title())
    print('Current URL:', page.url)
    inputs = page.locator('input').all()
    print('Found input count:', len(inputs))
    for idx, inp in enumerate(inputs):
        print(f"Input {idx}: aria-label={inp.get_attribute('aria-label')}, type={inp.get_attribute('type')}")
    browser.close()
