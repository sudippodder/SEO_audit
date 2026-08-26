from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    test_url = "http://localhost:8501/?page=auth&session=eyJlbWFpbCI6InBvZGRlci5zdWRpcEBnbWFpbC5jb20ifQ.ao7VrA.BYIXGWcoyJr8wfzU1clQFHzK78g"
    print("Navigating...")
    page.goto(test_url)
    page.wait_for_timeout(4000)
    
    # Click button containing remoteemployee or virtualemployee
    btn = page.locator('button:has-text("remoteemployee")').first
    if btn.count() == 0:
        btn = page.locator('button:has-text("virtualemployee")').first
    if btn.count() == 0:
        btn = page.locator('button:has-text("·")').first
        
    print("Found button:", btn.count())
    if btn.count() > 0:
        print("Clicking button...")
        btn.click()
        page.wait_for_timeout(4500)
        
    page.screenshot(path="scratch/report_click_view.png", full_page=False)
    print("Screenshot saved to scratch/report_click_view.png")
    browser.close()
