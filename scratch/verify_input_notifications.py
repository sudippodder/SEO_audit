import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 768})
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    # Click submit with empty fields
    page.locator('button:has-text("Run GEO Audit")').click()
    print('Submitted empty form...')
    time.sleep(1.5)
    
    page.screenshot(path='scratch/hero_validation_errors_below_inputs.png', full_page=False)
    print('Screenshot saved to scratch/hero_validation_errors_below_inputs.png')
    
    # Also test partial error (e.g. only URL filled, email missing)
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    url_input.fill('https://example.com')
    page.locator('button:has-text("Run GEO Audit")').click()
    time.sleep(1.5)
    page.screenshot(path='scratch/hero_email_error_only.png', full_page=False)
    print('Screenshot saved to scratch/hero_email_error_only.png')
    
    browser.close()
