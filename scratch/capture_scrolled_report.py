import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    email_input = page.locator('input[placeholder="Your Email (Required)"]')
    url_input.fill('https://example.com')
    email_input.fill('test@example.com')
    page.locator('button:has-text("Run GEO Audit")').click()
    
    for i in range(40):
        time.sleep(1)
        if page.locator('.lp-gated-preview-wrap').count() > 0:
            break
            
    time.sleep(2)
    page.evaluate('window.scrollTo(0, 650)')
    time.sleep(1)
    page.screenshot(path='scratch/completed_gated_modules_view.png', full_page=False)
    
    page.evaluate('window.scrollTo(0, 1400)')
    time.sleep(1)
    page.screenshot(path='scratch/completed_lock_overlay_view.png', full_page=False)
    
    print('Screenshots saved successfully!')
    browser.close()
