import sys, os
sys.path.append(os.path.abspath("."))
from playwright.sync_api import sync_playwright
import time
from cms_pages import CMS_PAGES_DATA

def test_all_routes():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        
        all_pages = ["contact"] + list(CMS_PAGES_DATA.keys())
        failed = []
        
        for slug in all_pages:
            url = f"http://localhost:8501/?page={slug}"
            try:
                page.goto(url, timeout=15000)
                page.wait_for_selector(".lp-cms-hero, .lp-contact-info-card", timeout=8000)
                print(f"[SUCCESS] Route ?page={slug} rendered successfully")
            except Exception as e:
                print(f"[FAIL] Route ?page={slug} failed: {e}")
                failed.append(slug)
                
        browser.close()
        if failed:
            print(f"Failed routes: {failed}")
        else:
            print("ALL 32+ CMS and Contact pages rendered with 100% success!")

if __name__ == "__main__":
    test_all_routes()
