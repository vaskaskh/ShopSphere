import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/")
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

PREPARE = """() => {
  document.querySelectorAll('[data-reveal]').forEach(el => { el.style.transitionDelay = '0ms'; el.classList.add('is-visible'); });
  document.querySelectorAll('.toast-stack').forEach(el => el.remove());
}"""


def shot(page, name, path, full_height=None):
    page.goto(BASE + path, wait_until="networkidle")
    page.evaluate(PREPARE)
    page.wait_for_timeout(700)
    if full_height:
        page.screenshot(path=str(OUT / f"{name}.png"), clip={"x": 0, "y": 0, "width": 1280, "height": full_height},
                        full_page=True)
    else:
        page.screenshot(path=str(OUT / f"{name}.png"))
    print("saved", name)


def csrf(page):
    html = page.content()
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def login(page, email, password):
    page.goto(BASE + "/login", wait_until="networkidle")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("button[type=submit].btn--primary")
    page.wait_for_load_state("networkidle")


def post(page, path, data):
    data = {**data, "csrf_token": csrf(page)}
    page.request.post(BASE + path, form=data)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)

    guest = browser.new_context(viewport={"width": 1280, "height": 820}, device_scale_factor=1.5, locale="ka-GE")
    page = guest.new_page()
    shot(page, "01_home", "/")
    shot(page, "02_catalog", "/products")
    shot(page, "03_product_detail", "/product/1")
    shot(page, "04_register", "/register")
    shot(page, "05_login", "/login")
    guest.close()

    ctx = browser.new_context(viewport={"width": 1280, "height": 820}, device_scale_factor=1.5, locale="ka-GE")
    page = ctx.new_page()
    login(page, "demo@shopsphere.ge", "Demo12345")
    page.goto(BASE + "/cart/", wait_until="networkidle")
    post(page, "/cart/clear", {})
    page.goto(BASE + "/products", wait_until="networkidle")
    ids = page.eval_on_selector_all("input[name=product_id]", "els => [...new Set(els.map(e => e.value))].slice(0, 3)")
    for pid in ids:
        post(page, "/cart/add", {"product_id": pid, "quantity": "1"})
    page.goto(BASE + "/cart/", wait_until="networkidle")
    post(page, "/cart/coupon", {"code": "SAVE10"})
    shot(page, "06_cart", "/cart/", full_height=960)
    shot(page, "07_checkout", "/checkout", full_height=1000)
    shot(page, "08_profile", "/profile")
    shot(page, "09_order_history", "/orders")
    first_order = page.eval_on_selector("a[href^='/orders/SS-']", "a => a.getAttribute('href')")
    shot(page, "09b_order_detail", first_order, full_height=1000)
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1280, "height": 820}, device_scale_factor=1.5, locale="ka-GE")
    page = ctx.new_page()
    login(page, "admin@shopsphere.ge", "Admin12345")
    shot(page, "10_admin_dashboard", "/admin/")
    shot(page, "11_admin_orders", "/admin/orders")
    ctx.close()

    mobile = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                                 has_touch=True, locale="ka-GE")
    page = mobile.new_page()
    shot(page, "12_mobile_catalog", "/products")
    mobile.close()
    browser.close()
