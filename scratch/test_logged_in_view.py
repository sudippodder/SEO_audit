import asyncio
from playwright.async_api import async_playwright

async def test_page():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        url = "http://localhost:8501/?page=auth&session=eyJlbWFpbCI6InBvZGRlci5zdWRpcEBnbWFpbC5jb20ifQ.ao7VrA.BYIXGWcoyJr8wfzU1clQFHzK78g"
        print(f"Navigating to {url}...")
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(3000)
        
        # Check navbar
        nav = await page.query_selector(".lp-nav")
        print(f"Navbar present: {nav is not None}")
        
        # Check hero form
        form = await page.query_selector(".lp-hero-form")
        print(f"Hero form present: {form is not None}")
        
        # Check footer
        footer = await page.query_selector(".lp-footer-dark")
        print(f"Footer present: {footer is not None}")
        
        # Take screenshot
        await page.screenshot(path="scratch/logged_in_dashboard.png", full_page=True)
        print("Screenshot saved to scratch/logged_in_dashboard.png")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_page())
