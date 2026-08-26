import sys, os, time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://localhost:8501', wait_until='networkidle', timeout=25000)
    time.sleep(2)
    
    os.makedirs('scratch', exist_ok=True)
    
    # Fill in inputs
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    email_input = page.locator('input[placeholder="Your Email (Required)"]')
    
    url_input.fill('https://example.com')
    email_input.fill('demo_lead@virtualemployee.com')
    time.sleep(0.5)
    
    # Click submit
    submit_btn = page.locator('button:has-text("Run GEO Audit")')
    submit_btn.click()
    print('Auditing initiated...')
    
    # Poll until gated lock card or overall score banner appears (up to 90s)
    start_t = time.time()
    while time.time() - start_t < 90:
        time.sleep(2)
        if page.locator('.lp-gated-lock-card').count() > 0 or page.locator('.score-banner').count() > 0:
            print('Gated report successfully detected!')
            break
            
    time.sleep(3)
    page.screenshot(path='scratch/flow_4_gated_report.png', full_page=True)
    print('4. Full gated report captured')
    
    # Click login button in the gate card
    gate_login = page.locator('button:has-text("Log In to View Full Report")')
    if gate_login.count() > 0:
        gate_login.click()
        time.sleep(3)
        page.screenshot(path='scratch/flow_5_auth_page.png', full_page=True)
        print('5. Auth page captured')
        
    browser.close()
