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
    time.sleep(0.5)
    
    page.locator('button:has-text("Run GEO Audit")').click()
    print('Clicked Run GEO Audit...')
    
    # Wait for completion and for gated report to render
    for i in range(40):
        time.sleep(1)
        if page.locator('.lp-gated-preview-wrap').count() > 0:
            print(f'Gated report rendered in {i+1}s!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/completed_gated_report_full_vertical.png', full_page=True)
    print('Saved scratch/completed_gated_report_full_vertical.png')
    browser.close()
