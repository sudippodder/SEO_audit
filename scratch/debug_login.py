import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    page.goto('http://localhost:8501/?page=auth', wait_until='networkidle')
    time.sleep(2)
    
    email_input = page.locator('input[aria-label="Email"]').first
    pwd_input = page.locator('input[aria-label="Password"]').first
    email_input.fill('admin@seoaudit.com')
    pwd_input.fill('admin123')
    page.locator('button:has-text("Login")').click()
    print('Clicked Login button')
    time.sleep(3)
    
    page.screenshot(path='scratch/login_result.png')
    print('Current URL after login:', page.url)
    print('Error messages:', page.locator('.stAlert, .stException').all_text_contents())
    browser.close()
