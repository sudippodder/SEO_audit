import sys, os, time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    # 1. Clean context for Initial State (126-907)
    context1 = browser.new_context(viewport={'width': 1440, 'height': 900})
    page1 = context1.new_page()
    page1.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    os.makedirs('scratch', exist_ok=True)
    page1.screenshot(path='scratch/verified_figma_126_907_initial.png')
    print('1. Initial State (126-907) screenshot saved!')
    
    # Fill inputs and submit
    url_in = page1.locator('input[placeholder="https://yourwebsite.com"]')
    em_in = page1.locator('input[placeholder="Your Email (Required)"]')
    url_in.fill('https://virtualemployee.com')
    em_in.fill('lead@virtualemployee.com')
    time.sleep(0.5)
    page1.screenshot(path='scratch/verified_figma_126_907_filled.png')
    
    page1.locator('button:has-text("Run GEO Audit")').click()
    print('2. Audit submitted, waiting for completion...')
    
    # Wait for Hero Result Card (126-983)
    for _ in range(45):
        time.sleep(1)
        if page1.locator('.lp-hero-result-card').count() > 0:
            print('Hero Result Card rendered!')
            break
            
    time.sleep(2)
    page1.screenshot(path='scratch/verified_figma_126_983_hero_result.png')
    print('3. Hero Result Card (126-983) screenshot saved!')
    
    # Scroll to see the full hero result with subscores and crawl summary
    hero_card = page1.locator('.lp-hero-result-card')
    if hero_card.count() > 0:
        hero_card.scroll_into_view_if_needed()
        time.sleep(1)
        page1.screenshot(path='scratch/verified_figma_126_983_scrolled.png')
        
    context1.close()
    browser.close()
