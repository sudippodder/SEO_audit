from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    test_url = "http://localhost:8501/?page=auth&session=eyJlbWFpbCI6InBvZGRlci5zdWRpcEBnbWFpbC5jb20ifQ.ao7VrA.BYIXGWcoyJr8wfzU1clQFHzK78g"
    print("Navigating...")
    page.goto(test_url)
    page.wait_for_timeout(3500)
    
    # Fill in URL
    url_input = page.locator('input[placeholder="https://yourwebsite.com"]')
    if url_input.count() > 0:
        print("Filling URL...")
        url_input.fill("https://example.com")
        
        # Click Run GEO Audit
        submit_btn = page.locator('button:has-text("Run GEO Audit")')
        if submit_btn.count() > 0:
            print("Submitting audit...")
            submit_btn.click()
            # Wait for audit to complete (approx 8-12 seconds)
            page.wait_for_timeout(12000)
            
    page.screenshot(path="scratch/live_audit_completed_view.png", full_page=False)
    print("Screenshot saved to scratch/live_audit_completed_view.png")
    browser.close()
