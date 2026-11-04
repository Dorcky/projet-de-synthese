"""Capture du wireframe basse-fidélité (12-wireframe.html) en PNG."""
from playwright.sync_api import sync_playwright
from pathlib import Path

HTML = Path(__file__).parent / "html" / "12-wireframe.html"
OUT = Path(__file__).parent / "images" / "12-wireframe.png"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1000, "height": 1400}, device_scale_factor=2)
    page.goto(f"file://{HTML}", wait_until="load")
    page.wait_for_timeout(400)
    page.locator(".page").screenshot(path=str(OUT))
    browser.close()

print(f"OK {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")
