import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 850})
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    email_input = page.locator('input[placeholder="Your Email (Required)"]')
    url_input.fill('https://virtualemployee.com')
    email_input.fill('lead@virtualemployee.com')
    time.sleep(0.5)
    
    page.locator('button:has-text("Run GEO Audit")').click()
    print('Clicked Run GEO Audit...')
    
    # Capture the progressing area
    time.sleep(1.0)
    page.screenshot(path='scratch/progressing_area_live_design.png', full_page=False)
    print('Captured progressing_area_live_design.png')
    
    # Wait for completion
    for _ in range(60):
        time.sleep(2)
        if page.locator('.lp-hero-result-card').count() > 0:
            print('Hero Result Card and Gated report rendered!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/completed_gated_report_design.png', full_page=True)
    print('Captured completed_gated_report_design.png')
    
    browser.close()
