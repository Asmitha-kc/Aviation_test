import sys
from playwright.sync_api import sync_playwright
from utils.auth_state import (
    app_origin,
    capture_session_storage,
    restore_session_storage,
    save_session_storage,
    session_storage_path,
)
from utils.config import BASE_URL

ROLES = ["super_admin", "customer_administrator", "finance_coordinator"]
role = sys.argv[1] if len(sys.argv) > 1 else "super_admin"
if role not in ROLES:
    raise SystemExit(f"Unknown role {role!r}. Choose from: {', '.join(ROLES)}")

STATE = f".auth/{role}.json"


def save_state(context, page):
    context.storage_state(path=STATE)
    save_session_storage(
        session_storage_path(STATE),
        app_origin(BASE_URL),
        capture_session_storage(page),
    )


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=False)
    context = browser.new_context(storage_state=STATE)
    restore_session_storage(context, session_storage_path(STATE), app_origin(BASE_URL))
    page = context.new_page()
    page.goto(f"{BASE_URL}/dashboard")
    page.wait_for_load_state("networkidle")
    save_state(context, page)
    try:
        page.pause()
    finally:
        try:
            save_state(context, page)
        except Exception:
            pass