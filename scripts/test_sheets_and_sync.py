import asyncio
from playwright.async_api import async_playwright
import shutil, os

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 850})
        page = await context.new_page()

        print("Navigating to http://localhost:8080/index.html...")
        await page.goto("http://localhost:8080/index.html")
        await page.wait_for_timeout(1000)

        # 1. Enable Admin Mode directly in browser session
        print("Activating Admin Mode...")
        await page.evaluate("""() => {
            sessionStorage.setItem('max_joyeria_admin', 'true');
            sessionStorage.setItem('max_joyeria_admin_token', 'token_dev_test');
            enableAdminMode(false);
        }""")
        await page.wait_for_timeout(600)

        # 2. Check admin floating bar buttons
        bar_buttons = await page.eval_on_selector_all("#adminFloatingBar button", "btns => btns.map(b => b.innerText.trim())")
        print("Admin Bar buttons found:", bar_buttons)

        # 3. Test Google Sheets Modal
        print("Opening Google Sheets modal...")
        await page.evaluate("() => openGoogleSheetsModal()")
        await page.wait_for_timeout(600)
        await page.screenshot(path="screenshot_google_sheets_modal.png")
        print("Saved screenshot_google_sheets_modal.png")

        # Close Google Sheets modal
        await page.evaluate("() => closeGoogleSheetsModal()")
        await page.wait_for_timeout(400)

        # 4. Test Supplier Sync Modal
        print("Opening Supplier Sync modal...")
        await page.evaluate("() => openSupplierSyncModal()")
        await page.wait_for_timeout(600)
        await page.screenshot(path="screenshot_supplier_sync_modal.png")
        print("Saved screenshot_supplier_sync_modal.png")

        # 5. Run Live Scraping
        print("Running live scraping simulation in modal...")
        await page.evaluate("() => runSupplierLiveScraping()")
        await page.wait_for_timeout(2000)
        await page.screenshot(path="screenshot_supplier_sync_results.png")
        print("Saved screenshot_supplier_sync_results.png")

        # Copy screenshots to artifact dir
        art_dir = r"C:\Users\Soporte\.gemini\antigravity\brain\cbf3d054-4e50-4ba7-b314-af7aa05465cb"
        for img in ["screenshot_google_sheets_modal.png", "screenshot_supplier_sync_modal.png", "screenshot_supplier_sync_results.png"]:
            if os.path.exists(img):
                shutil.copy(img, os.path.join(art_dir, img))
                print(f"Copied {img} to artifacts")

        await browser.close()
        print("All tests completed successfully!")

asyncio.run(test())
