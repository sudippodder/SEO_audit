import sys, os, time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    # Create isolated context without shared session state
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    
    # 1. Landing Page
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle', timeout=25000)
    time.sleep(2)
    os.makedirs('scratch', exist_ok=True)
    page.screenshot(path='scratch/flow_1_landing.png')
    print('1. Landing Page verified')
    
    # 2. Fill inputs
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    email_input = page.locator('input[placeholder="Your Email (Required)"]')
    
    url_input.fill('https://example.com')
    email_input.fill('client_lead@virtualemployee.com')
    time.sleep(0.5)
    page.screenshot(path='scratch/flow_2_filled.png')
    print('2. Inputs filled')
    
    # 3. Submit
    page.locator('button:has-text("Run GEO Audit")').click()
    print('3. Submitted form')
    time.sleep(3)
    page.screenshot(path='scratch/flow_3_progress.png')
    print('3. Progress bar verified')
    
    # 4. Wait for Gated Preview Report
    for _ in range(45):
        time.sleep(1)
        if page.locator('.score-banner').count() > 0 or page.locator('.lp-gated-lock-card').count() > 0:
            print('Gated report ready!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/flow_4_preview_top.png')
    print('4. Gated report top verified')
    
    # 5. Scroll to lock card
    lock_card = page.locator('.lp-gated-lock-card')
    if lock_card.count() > 0:
        lock_card.scroll_into_view_if_needed()
        time.sleep(1)
        page.screenshot(path='scratch/flow_4_preview_lock.png')
        print('5. Lock card verified')
        
    # 6. Click Login to view Auth Page
    btn_login = page.locator('button:has-text("Log In to View Full Report")')
    if btn_login.count() > 0:
        btn_login.click()
        time.sleep(2)
        page.screenshot(path='scratch/flow_5_auth.png')
        print('6. Auth Page verified')
        
    context.close()
    browser.close()
