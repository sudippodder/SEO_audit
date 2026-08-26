import sys, os, time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://localhost:8501', wait_until='networkidle')
    time.sleep(2)
    
    # Fill and submit
    if page.locator('input[placeholder="https://yourwebsite.com"]').count() > 0:
        page.locator('input[placeholder="https://yourwebsite.com"]').fill('https://example.com')
        page.locator('input[placeholder="Your Email (Required)"]').fill('test@virtualemployee.com')
        page.locator('button:has-text("Run GEO Audit")').click()
        print('Submitted audit, waiting for completion...')
        
    for _ in range(60):
        time.sleep(2)
        if page.locator('.lp-hero-result-card').count() > 0:
            print('Hero Result Card is visible!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/final_figma_126_983_hero_card.png', full_page=False)
    
    # Scroll down to see full card and lock card
    hero_card = page.locator('.lp-hero-result-card')
    if hero_card.count() > 0:
        hero_card.scroll_into_view_if_needed()
        time.sleep(1)
        page.screenshot(path='scratch/final_figma_126_983_hero_scrolled.png', full_page=False)
        
    browser.close()
