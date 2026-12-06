"""ACCEPTANCE (Opus viết, Codex không sửa). V3CUT Bước 0 — Khanh quyết 27/11/2026 chuyển mini app môi giới sang v3
bằng công tắc WEBAPP_UI (core/config.py), kế hoạch docs/design/v3-cutover-plan-2026-11-26.md mục 2, 3.1, 3.5, phụ lục C.

  A  Link Quản trị trong tin bot ops (kho_age: tin "căn bị báo trái nhau"; kho_review: tin gom cặp chấm;
     ops_signals_data.kho_wait) theo công tắc: v2 -> /v2/admin/..., v3 -> /v3/admin/...; công tắc đọc lúc gọi.
  B  /v3/tools (Chromium thật 390x844, thế giới bịa của tests/acceptance/v3rest/test_v3rest_fix.py): tự chuyển sang
     /v3/listings, thấy màn Quản lý căn, không lỗi console, lịch sử không còn /tools (Back không quay lại /tools).
  C  webapp/static/v3/index.html không nạp /static/v2/pages-tools.js.
  D  Bot khách thuê vẫn ghim v2 khi WEBAPP_UI=v3.

Đỏ tới khi Codex làm xong phần của mình là đúng. Không DB thật, không tên/số thật.
Chạy: python -m pytest tests/test_v3_cutover_step0.py -q -p no:cacheprovider
"""
import importlib.util
import re
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KHO_DIR = ROOT / "tests" / "acceptance" / "khoreview"
if str(KHO_DIR) not in sys.path:
    sys.path.insert(0, str(KHO_DIR))
import khoreview_harness as KH  # noqa: E402

_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_step0", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)

world = R.world          # fixture Playwright dùng chung (module scope), như tests/acceptance/v3left/test_v3left.py


# ------------------------------------------------------------------------------------------------ A


class _Wire:
    """Thay tgkit.admin_notify._post: ghi (token, method, payload), trả ok."""

    def __init__(self):
        self.calls = []

    def __call__(self, token, method, payload):
        self.calls.append((token, method, payload))
        return {"ok": True, "result": {"message_id": len(self.calls)}}

    def urls(self):
        return [b["web_app"]["url"] for _, m, p in self.calls if m == "sendMessage"
                for row in (p.get("reply_markup") or {}).get("inline_keyboard", []) for b in row if "web_app" in b]


@pytest.fixture
def kworld(monkeypatch, tmp_path):
    from core import config
    import tgkit.admin_notify as an
    w = KH.World(monkeypatch, str(tmp_path / "step0.db"))
    wire = _Wire()
    monkeypatch.setattr(an, "_post", wire)
    monkeypatch.setattr(config, "BOT_TOKEN", KH.BROKER_TOKEN)
    monkeypatch.setenv("OPS_BOT_TOKEN", KH.OPS_TOKEN)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    w.wire = wire
    return w


def _conflict(w):
    """Một căn hai môi giới: A báo Đã thuê, B báo Còn trống (như tests/acceptance/khoreview/test_age.py)."""
    import sqlite3
    from contextlib import closing
    w.add("kA", KH.A, ["S1", "S2", "Ua"])
    w.add("kB", KH.B, ["S1", "S2", "Ub"], price_vnd=11_500_000)
    w.set_status("kA", "rented")
    now = time.time()
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=NULL WHERE id='kA'", (now, now))
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id='kB'",
                     (now - 5 * KH.DAY, now - 5 * KH.DAY, now - KH.DAY))
        conn.commit()


def _urls_after_detail(kworld):
    """OPSLOG 06/12 (Khanh): every ops message starts with exactly one «Xem chi tiết» button -> /v3/admin/ops/<id>.
    Checked and removed here; the link that follows the v2/v3 switch must be the only other one."""
    urls = kworld.wire.urls()
    assert re.fullmatch(re.escape(KH.WEBAPP_URL) + r"/v3/admin/ops/[^/]+", urls[0]), urls
    return urls[1:]


@pytest.mark.parametrize("ui", ["v2", "v3"])
def test_a_kho_age_hold_message_link_follows_switch(kworld, monkeypatch, ui):
    from core import config
    from db import kho_age
    monkeypatch.setattr(config, "WEBAPP_UI", ui)
    _conflict(kworld)
    kho_age.tick(path=kworld.path, now=time.time())
    assert _urls_after_detail(kworld) == [f"{KH.WEBAPP_URL}/{ui}/admin/khoage"]


def test_a_kho_review_digest_link_follows_switch_read_at_call_time(kworld, monkeypatch):
    from core import config
    from db import kho_review
    for i in range(kho_review.GROUP_BATCH):
        kworld.maybe_pair(i)
    kho_review.scan(path=kworld.path, now=KH.T0)
    seen = {}
    for ui in ("v2", "v3", "v2"):                     # cùng một tiến trình, không nạp lại module
        monkeypatch.setattr(config, "WEBAPP_UI", ui)
        due = kho_review.digest_due(path=kworld.path, now=KH.T0 + 60)
        assert due is not None
        seen.setdefault(ui, set()).add(due["url"])
    assert seen == {"v2": {f"{KH.WEBAPP_URL}/v2/admin/khoreview"}, "v3": {f"{KH.WEBAPP_URL}/v3/admin/khoreview"}}
    # Tin gửi thật qua bot ops cũng mang đúng link.
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    assert kho_review.run_digest(kho_review.send_via_ops, path=kworld.path, now=KH.T0 + 60) is True
    assert _urls_after_detail(kworld) == [f"{KH.WEBAPP_URL}/v3/admin/khoreview"]


def test_a_ops_signal_kho_wait_link_follows_switch_read_at_call_time(kworld, monkeypatch):
    from core import config
    from account import ops_signals_data
    from db import kho_review
    kworld.maybe_pair(0)
    kho_review.scan(path=kworld.path, now=KH.T0)
    later = KH.T0 + ops_signals_data.KHO_WAIT_AFTER + 60
    for ui in ("v2", "v3"):
        monkeypatch.setattr(config, "WEBAPP_UI", ui)
        signals = ops_signals_data.kho_wait(later, path=kworld.path)
        assert [s["data"]["url"] for s in signals] == [f"{KH.WEBAPP_URL}/{ui}/admin/khoreview"], ui


# ------------------------------------------------------------------------------------------------ B

TOOLS_URL = re.compile(r"/v3/tools(?:[?#]|$)")


def test_b_v3_tools_lands_on_listings_without_tools_in_history(world):
    # BackButton giả ghi lại hàm onClick để bấm thử; còn lại giống FAKE_TG của V3REST.
    fake_tg = R.FAKE_TG.replace(
        "BackButton:b()",
        "BackButton:{show:function(){window.__bb.visible=true},hide:function(){window.__bb.visible=false},"
        "onClick:function(f){window.__bb.fn=f},offClick:function(){window.__bb.fn=null},isVisible:false}")
    fake_tg = "window.__bb={visible:false,fn:null};" + fake_tg.replace("%SCHEME%", "light")
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    try:
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=fake_tg))
        page = ctx.new_page()
        errors, navigated = [], []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("%s/v3/tools?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_selector(".v3-llist", state="visible", timeout=15000)   # màn Quản lý căn (pages-listings.js)
        page.wait_for_timeout(300)
        assert re.search(r"/v3/listings(?:[?#]|$)", page.url), page.url
        # Router v3 tự đẩy mục trang chính dưới trang con (router.js PF.push), nên không đếm history.length;
        # thay vào đó: mọi lần chuyển trang sau khi đứng ở /listings (Back của Telegram, Back trình duyệt) không ghé /tools.
        page.on("framenavigated", lambda f: navigated.append(f.url) if f == page.main_frame else None)
        if page.evaluate("!!(window.__bb && window.__bb.visible && window.__bb.fn)"):
            page.evaluate("window.__bb.fn()")                                # bấm BackButton của Telegram
            page.wait_for_timeout(500)
            assert not TOOLS_URL.search(page.url), page.url
        page.go_back(wait_until="domcontentloaded", timeout=3000)
        page.wait_for_timeout(300)
        assert not TOOLS_URL.search(page.url), page.url
        assert not [u for u in navigated if TOOLS_URL.search(u)], navigated
        assert errors == [], errors
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ C


def test_c_v3_index_does_not_load_v2_tools_page():
    index = (ROOT / "webapp" / "static" / "v3" / "index.html").read_text(encoding="utf-8")
    assert "/static/v2/pages-tools.js" not in index


# ------------------------------------------------------------------------------------------------ D


def test_d_renter_bot_on_v3_whatever_broker_switch(monkeypatch):
    from core import config
    import test_webapp_ui_prefix as prefix
    from renter import renter_menu
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", "https://x.example")
    prefix.test_renter_calls_pin_v3()
    assert renter_menu.menu_button().web_app.url == "https://x.example/v3/me"
