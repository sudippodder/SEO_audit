import asyncio
from playwright.async_api import async_playwright

async def test_scroll():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        url = "http://localhost:8501/?page=auth&session=eyJlbWFpbCI6InBvZGRlci5zdWRpcEBnbWFpbC5jb20ifQ.ao7VrA.BYIXGWcoyJr8wfzU1clQFHzK78g"
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(2000)
        footer = await page.query_selector(".lp-footer-dark")
        if footer:
            await footer.scroll_into_view_if_needed()
            await page.wait_for_timeout(1000)
            await page.screenshot(path="scratch/footer_screenshot2.png")
            print("Footer screenshot saved successfully.")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_scroll())
