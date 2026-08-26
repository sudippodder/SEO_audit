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
        if page.locator('.lp-gmod-card').count() > 0:
            print('Gated cards found in DOM!')
            break
            
    time.sleep(2)
    # Scroll to the 2-column dimension cards
    page.locator('.lp-gmod-card').first.scroll_into_view_if_needed()
    time.sleep(1)
    page.screenshot(path='scratch/gated_two_column_cards_view.png')
    
    # Scroll to the lock card overlay
    page.locator('.lp-lock-overlay-box').scroll_into_view_if_needed()
    time.sleep(1)
    page.screenshot(path='scratch/gated_lock_overlay_view.png')
    
    print('Screenshots captured successfully!')
    browser.close()
