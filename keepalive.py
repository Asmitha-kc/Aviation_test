# keepalive.py
import time
from playwright.sync_api import sync_playwright

URL = "https://dev.bewinged.hellobpcl.in/dashboard"

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=False)
    context = browser.new_context(storage_state=".auth/super_admin.json")
    page = context.new_page()
    page.goto(URL)
    end = time.time() + 3 * 60 * 60   # 3 hours
    while time.time() < end:
        time.sleep(300)               # every 5 minutes
        page.reload()
        print("session refreshed")
    context.storage_state(path=".auth/super_admin.json")
    browser.close()