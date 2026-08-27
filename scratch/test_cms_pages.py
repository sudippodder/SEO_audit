from playwright.sync_api import sync_playwright
import time

def test_cms_pages():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        
        # 1. Test Contact Page
        print("Testing /?page=contact...")
        page.goto("http://localhost:8501/?page=contact", timeout=30000)
        page.wait_for_selector(".lp-contact-info-card", timeout=15000)
        page.screenshot(path="scratch/contact_page_view.png", full_page=False)
        print("Contact page screenshot saved.")
        
        # Test filling contact form
        name_inp = page.locator('input[aria-label="Full Name"]')
        email_inp = page.locator('input[aria-label="Business Email"]')
        if name_inp.count() > 0 and email_inp.count() > 0:
            print("Filling contact form...")
            name_inp.fill("John Doe")
            email_inp.fill("john.doe@techstartup.io")
            send_btn = page.locator('button:has-text("Send Inquiry")')
            if send_btn.count() > 0:
                send_btn.click()
                time.sleep(2)
                page.screenshot(path="scratch/contact_submitted_view.png", full_page=False)
                print("Contact submitted screenshot saved.")
                
        # 2. Test About Us Page
        print("Testing /?page=about-us...")
        page.goto("http://localhost:8501/?page=about-us", timeout=30000)
        page.wait_for_selector(".lp-cms-hero", timeout=15000)
        page.screenshot(path="scratch/about_page_view.png", full_page=False)
        print("About Us screenshot saved.")
        
        # 3. Test Testimonials Page
        print("Testing /?page=testimonials...")
        page.goto("http://localhost:8501/?page=testimonials", timeout=30000)
        page.wait_for_selector(".lp-cms-hero", timeout=15000)
        page.screenshot(path="scratch/testimonials_page_view.png", full_page=False)
        print("Testimonials screenshot saved.")

        # 4. Test Why VE Page
        print("Testing /?page=why-virtual-employee...")
        page.goto("http://localhost:8501/?page=why-virtual-employee", timeout=30000)
        page.wait_for_selector(".lp-cms-hero", timeout=15000)
        page.screenshot(path="scratch/why_ve_page_view.png", full_page=False)
        print("Why VE screenshot saved.")
        
        # 5. Test Privacy Policy Page
        print("Testing /?page=privacy-policy...")
        page.goto("http://localhost:8501/?page=privacy-policy", timeout=30000)
        page.wait_for_selector(".lp-cms-hero", timeout=15000)
        page.screenshot(path="scratch/privacy_page_view.png", full_page=False)
        print("Privacy Policy screenshot saved.")
        
        browser.close()
        print("All CMS tests finished!")

if __name__ == "__main__":
    test_cms_pages()
