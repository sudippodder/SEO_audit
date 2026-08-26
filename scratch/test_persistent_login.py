import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    
    # 1. Open Auth page
    print("Navigating to auth page...")
    page.goto('http://localhost:8501/?page=auth', wait_until='networkidle')
    time.sleep(2)
    
    # 2. Login
    email_input = page.locator('input[aria-label="Email"]').first
    pwd_input = page.locator('input[aria-label="Password"]').first
    email_input.fill('admin@admin.com')
    pwd_input.fill('admin123')
    page.locator('button:has-text("Login")').click()
    print("Clicked login...")
    
    # Wait for dashboard to load
    time.sleep(3)
    sidebar_text = page.locator('[data-testid="stSidebar"]').inner_text()
    assert 'admin@admin.com' in sidebar_text, f"Expected admin in sidebar, got: {sidebar_text}"
    print("[SUCCESS] Successfully logged in! Current URL:", page.url)
    page.screenshot(path='scratch/logged_in_dashboard.png')
    
    # 3. Refresh the page (Simulate F5 / Reload)
    print("Refreshing page (page.reload())...")
    page.reload(wait_until='networkidle')
    time.sleep(3)
    
    # Verify user is STILL logged in
    refreshed_sidebar = page.locator('[data-testid="stSidebar"]').inner_text()
    assert 'admin@admin.com' in refreshed_sidebar, f"User was logged out after refresh! Sidebar: {refreshed_sidebar}"
    print("[SUCCESS] Successfully verified user remains logged in after page refresh!")
    page.screenshot(path='scratch/after_refresh_still_logged_in.png')
    
    # 4. Open Profile/Settings in sidebar and click Logout
    print("Testing logout...")
    page.locator('text=Profile / Settings').click()
    time.sleep(1)
    page.locator('button:has-text("Logout")').click()
    time.sleep(3)
    
    # Verify user is logged out (Landing page shown)
    landing_heading = page.locator('h1:has-text("Free AI SEO Audit")').count()
    assert landing_heading > 0, "Expected landing page after logout"
    print("[SUCCESS] Successfully logged out! Current URL:", page.url)
    page.screenshot(path='scratch/after_logout_landing_page.png')
    
    browser.close()
    print("[ALL TESTS PASSED] Persistent login verified successfully!")
