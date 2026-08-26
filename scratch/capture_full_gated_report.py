import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    # Wait until either the full report or result card appears
    print('Waiting for audit to complete...')
    for _ in range(90):
        time.sleep(2)
        if page.locator('.lp-gated-preview-wrap').count() > 0 or page.locator('.lp-hero-result-card').count() > 0:
            print('Found completed audit card and 2-column gated report!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/completed_gated_report_fullpage.png', full_page=True)
    print('Saved scratch/completed_gated_report_fullpage.png')
    browser.close()
