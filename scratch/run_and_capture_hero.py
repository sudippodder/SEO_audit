import sys, os, time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://localhost:8501/?page=landing', wait_until='networkidle')
    time.sleep(2)
    
    # Fill inputs
    inputs = page.locator('.lp-hero-form input').all()
    if len(inputs) >= 2:
        inputs[0].fill('https://example.com')
        inputs[1].fill('client@virtualemployee.com')
        page.locator('button:has-text("Run GEO Audit")').click()
        print('Audit started...')
        
    # Wait for result card
    for _ in range(60):
        time.sleep(2)
        if page.locator('.lp-hero-result-card').count() > 0:
            print('Hero Result Card appeared!')
            break
            
    time.sleep(2)
    page.screenshot(path='scratch/hero_card_full_verified.png', full_page=False)
    
    hero_card = page.locator('.lp-hero-result-card')
    if hero_card.count() > 0:
        hero_card.scroll_into_view_if_needed()
        time.sleep(1)
        page.screenshot(path='scratch/hero_card_scrolled_verified.png', full_page=False)
        print('Scrolled screenshot saved!')
        
    browser.close()
