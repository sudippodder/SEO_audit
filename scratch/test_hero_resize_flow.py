import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 768})
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    email_input = page.locator('input[placeholder="Your Email (Required)"]')
    url_input.fill('https://example.com')
    email_input.fill('lead@test.com')
    time.sleep(0.5)
    page.screenshot(path='scratch/hero_inputs_filled_exact.png')
    
    page.locator('button:has-text("Run GEO Audit")').click()
    print('Clicked Run GEO Audit...')
    
    for _ in range(60):
        time.sleep(2)
        if page.locator('.lp-hero-result-card').count() > 0:
            print('Hero Result Card rendered successfully!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/hero_result_card_exact.png', full_page=False)
    browser.close()
