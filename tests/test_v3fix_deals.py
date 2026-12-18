"""V3FIX 27/11/2026 (lượt deals): Hoa hồng /v3/deals số liệu nhất quán, chi tiết /v3/deals/:id có mốc Chốt thuê -> Phí sàn.

Quyết định giữ (không theo mẫu 19/11): Khanh 23/11 (docs/design/v3-qa3-spec-2026-11-23.md) phí sàn tính theo hoa hồng,
không "30% tiền thuê"; nút phí là "Đã nộp phí sàn" (không phải "Đã thu phí") và cần API.dealFeeBill chưa có trong api2.js;
form sửa ở /deals/:id + nút "Lưu thay đổi" do test_v3_n5 ghim. F7 theo QA3 Q15 từ vòng 2 (27/11): test cuối tệp.

Khuôn như tests/test_v3_qa1.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả, khung 390x844.
Chạy: python -m pytest tests/test_v3fix_deals.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as dt
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_qa1 import open_page, close, DEALS, DEAL1, DAY

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790431
NOW = int(time.time()) // 3600 * 3600


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3fixdeals") / "v3fixdeals.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3fixdeals", "V3 Fix")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, posts=[])
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


JS_TILES = """() => [...document.querySelectorAll('.v3-page .v3-tile')].map(t => ({
  label: (t.querySelector('.v3-tile__h') || {textContent: ''}).textContent.replace(/\\s+/g, ' ').trim(),
  value: (t.querySelector('.v3-tile__n') || {textContent: ''}).textContent.replace(/\\s+/g, ' ').trim(),
  hint: (t.querySelector('.v3-tile__s') || {textContent: ''}).textContent.replace(/\\s+/g, ' ').trim()}))"""


def deals_list(world, data):
    page = open_page(world, "/deals", mocks=[(r"/api/deals(\?|$)", 200, data)], wait=".v3-page [data-list] .v3-tile")
    try:
        return {"tiles": page.evaluate(JS_TILES), "text": page.evaluate("() => document.querySelector('.v3-page').innerText")}
    finally:
        close(page)


# Ca ảnh 31-hoa-hong: phí hiện, một giao dịch khách riêng (phí 0) nằm ở negotiating, không deal nào "settled".
OWN = dict(DEAL1, id="d9", client_name="David Kim", commission_vnd=12_000_000, fee_paid=False)
DEALS_OWN = {"month": "2026-11", "month_total": 12_000_000, "fee_paid_vnd": 0, "fee_owed_vnd": 0,
             "closed": [], "negotiating": [OWN]}
PAID = dict(DEAL1, paid=True, fee_paid=True, can_edit=False)
OWE = dict(DEAL1, id="d2", client_name="Anh Minh", commission_vnd=8_000_000, fee_paid=False)
DEALS_OWE = {"month": "2026-11", "month_total": 22_000_000, "fee_paid_vnd": 4_200_000, "fee_owed_vnd": 2_400_000,
             "closed": [PAID], "negotiating": [OWE]}


@pytest.mark.parametrize("data", [DEALS_OWN, DEALS_OWE, DEALS], ids=["own-zero-fee", "owed", "hidden"])
def test_deals_every_count_equals_total(world, data):
    """Ảnh 31: '0 giao dịch · hoa hồng 0 đ' đứng cạnh '1 giao dịch' -> mọi 'N giao dịch' trên màn phải bằng tổng."""
    res = deals_list(world, data)
    total = len(data["closed"]) + len(data["negotiating"])
    counts = [int(n) for n in re.findall(r"(\d+)\s+giao dịch", res["text"])]
    assert counts and all(n == total for n in counts), "số giao dịch lệch tổng %d: %s\n%s" % (total, counts, res["text"])
    assert not re.search(r"0 giao dịch|hoa hồng 0 ₫", res["text"]), res["text"]


def test_deals_fee_tile_reads_one_story(world):
    """Một ô phí sàn: còn nợ là số chính, đã nộp nằm ở dòng phụ (cùng nguồn month_summary, không đếm theo nhóm)."""
    res = deals_list(world, DEALS_OWE)
    fee = [t for t in res["tiles"] if t["label"].startswith("Phí giới thiệu")]
    assert [t["label"] for t in fee] == ["Phí giới thiệu còn nợ"], res["tiles"]
    assert fee[0]["value"].replace(" ", "") == "2,4tr", fee
    assert "đã nộp" in fee[0]["hint"] and "4,2tr" in fee[0]["hint"].replace(" ", ""), fee
    money = [t for t in res["tiles"] if t["label"].startswith("Hoa hồng")]
    assert money and money[0]["value"].replace(" ", "") == "22tr", res["tiles"]


# ------------------------------------------------------------------------------------------ /deals/:id mốc
JS_STEPS = """() => ({
  steps: [...document.querySelectorAll('.v3-page [data-step]')].map(s => ({k: s.getAttribute('data-step'),
    done: s.classList.contains('is-done'), t: s.innerText.replace(/\\s+/g, ' ').trim()})),
  main: (document.querySelector('.actionbar__btn--main') || {textContent: ''}).textContent.trim(),
  inputs: [...document.querySelectorAll('.v3-page [name]')].map(i => i.getAttribute('name')),
  text: document.querySelector('.v3-page').innerText})"""


def detail(world, data, did="d1"):
    page = open_page(world, "/deals/" + did, mocks=[(r"/api/deals(\?|$)", 200, data)], wait=".v3-page [data-step]", settle=600)
    try:
        return page.evaluate(JS_STEPS)
    finally:
        close(page)


def vn_day(ts):
    return (dt.datetime.utcfromtimestamp(ts) + dt.timedelta(hours=7)).strftime("%d/%m/%Y")


def test_deal_detail_steps_above_form_keep_save(world):
    r = detail(world, DEALS)
    assert [s["k"] for s in r["steps"]] == ["closed", "fee"], r["steps"]
    closed = r["steps"][0]
    assert closed["done"] and "Chốt thuê" in closed["t"] and vn_day(DEAL1["closed_at"]) in closed["t"], closed
    assert "14tr" in closed["t"].replace(" ", ""), closed
    assert {"commission_amount", "closed_date", "notes"} <= set(r["inputs"]), r["inputs"]
    assert r["main"] == "Lưu thay đổi", r["main"]


@pytest.mark.parametrize("data,did,want,done", [
    (DEALS, "d1", "được miễn", False),
    (DEALS_OWN, "d9", "Không có phí giới thiệu", True),
    (DEALS_OWE, "d2", "Chưa thanh toán", False),
    (dict(DEALS_OWE, negotiating=[dict(OWE, can_edit=False, bill_pending=True)]), "d2", "Chờ admin duyệt", False),
    (DEALS_OWE, "d1", "Đã thanh toán", True),
], ids=["hidden", "zero", "owed", "bill-pending", "paid"])
def test_deal_detail_fee_step_text(world, data, did, want, done):
    r = detail(world, data, did)
    fee = [s for s in r["steps"] if s["k"] == "fee"]
    assert fee and want in fee[0]["t"] and fee[0]["done"] == done, (want, r["steps"])
    assert "30%" not in r["text"] and "Đã thu phí" not in r["text"], "Khanh 23/11: phí theo hoa hồng, nút là 'Đã nộp phí sàn'"


# ----------------------------------------------------------------------------- vòng 2: F7 theo QA3 Q15 (trình duyệt thật)
def test_f7_lease_chip_fills_box_and_numeric_keyboard(world):
    page = open_page(world, "/deals/new", wait="[data-row=\"lease_months\"] [data-v]", settle=500)
    try:
        inp = page.locator("input[name=\"lease_months\"]")
        assert inp.get_attribute("inputmode") == "numeric" and inp.get_attribute("type") == "text"
        page.click("[data-row=\"lease_months\"] [data-v=\"12\"]")
        page.wait_for_timeout(150)
        assert inp.input_value() == "12"
        on = page.evaluate("() => [...document.querySelectorAll('[data-row=\"lease_months\"] [data-v]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.getAttribute('data-v'))")
        assert on == ["12"], on
        inp.fill("18")
        page.wait_for_timeout(100)
        on = page.evaluate("() => [...document.querySelectorAll('[data-row=\"lease_months\"] [data-v]')].filter(b => b.getAttribute('aria-pressed') === 'true').length")
        assert on == 0, "gõ tay số khác thì không chip nào bật"
        out = ROOT / "ui" / "v3fix-2026-11-27" / "sau"
        out.mkdir(parents=True, exist_ok=True)
        page.evaluate("() => document.querySelector('[data-row=\"rent_price_vnd\"]').scrollIntoView({block: 'center'})")
        page.screenshot(path=str(out / "26-ghi-nhan-hoa-hong-q15.png"))
    finally:
        close(page)
