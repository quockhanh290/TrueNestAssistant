import asyncio
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server
    from db import listing_rules

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("descbtn") / "descbtn.db")
    server.DEV_MODE = True
    db.init_db()
    broker = 790102
    db.get_or_create_broker(broker, "descbtn", "DESCBTN")
    parsed = {"building_name": "Căn DESCBTN", "price_vnd": 15_000_000,
              "district": "Sơn Trà", "description": "Mô tả đang có"}
    shown = db.create_listing(broker, raw_text="DESCBTN", status="submitted", parsed=parsed)
    hidden_parsed = dict(parsed, description="")
    hidden = db.create_listing(broker, raw_text="DESCBTN HIDDEN", status="submitted", parsed=hidden_parsed)
    assert listing_rules.generate_post_for(broker, shown, "vi")["ok"]
    assert listing_rules.generate_post_for(broker, hidden, "vi")["ok"]
    free_text = "Ban công rộng, nắng sớm dịu và chủ nhà phản hồi nhanh."
    db.save_post(shown, db.get_saved_post(shown, "vi") + "\n\n" + free_text, "vi")
    preview = listing_rules.preview_post_description(broker, shown, "vi")
    assert preview["ok"]
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield SimpleNamespace(db=db, rules=listing_rules, broker=broker, shown=shown,
                          hidden=hidden, preview=preview["description"], base=base)
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _url(w, listing):
    return f"{w.base}/v2/listings/{listing}/edit?demo=1&broker_id={w.broker}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_button_is_shown_only_when_preview_has_broker_free_text(world):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(_url(world, world.shown), wait_until="networkidle")
        assert page.get_by_role("button", name="Lấy từ bài đăng").is_visible()
        page.goto(_url(world, world.hidden), wait_until="networkidle")
        assert page.get_by_role("button", name="Lấy từ bài đăng").count() == 0
        browser.close()


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_tap_fills_without_save_and_enables_normal_save_button(world):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        saves = []
        page.on("request", lambda r: saves.append(r) if r.method == "PUT" and "/api/listing/" in r.url else None)
        page.on("dialog", lambda d: d.accept())
        page.goto(_url(world, world.shown), wait_until="networkidle")
        page.get_by_role("button", name="Lấy từ bài đăng").click()
        page.locator('textarea[name="description"]').wait_for()
        assert page.locator('textarea[name="description"]').input_value() == world.preview
        assert page.get_by_role("button", name="Lưu thay đổi").is_enabled()
        assert saves == []
        browser.close()


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_existing_description_requires_confirmation_before_overwrite(world):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.on("dialog", lambda d: d.dismiss())
        page.goto(_url(world, world.shown), wait_until="networkidle")
        before = page.locator('textarea[name="description"]').input_value()
        page.get_by_role("button", name="Lấy từ bài đăng").click()
        page.wait_for_timeout(50)
        assert page.locator('textarea[name="description"]').input_value() == before
        browser.close()


class Query:
    def __init__(self, uid, data):
        self.from_user = SimpleNamespace(id=uid)
        self.data = data
        self.text = None
        self.reply_markup = None

    async def answer(self, *args, **kwargs):
        pass

    async def edit_message_text(self, text, reply_markup=None, **kwargs):
        self.text, self.reply_markup = text, reply_markup


def _buttons(markup):
    return [(b.text, b.callback_data) for row in markup.inline_keyboard for b in row]


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_bot_prompt_button_follows_rule_and_reuses_preview_flow(world):
    from listings import feat_listings
    from listings import feat_write

    ctx = SimpleNamespace(user_data={})
    shown_q = Query(world.broker, f"editfield:{world.shown}:description:0:s:a")
    asyncio.run(feat_listings._prompt_edit_field(shown_q, world.shown, "description", "0", "s:a", ctx))
    assert ("Lấy từ bài đăng", f"postdesc:{world.shown}") in _buttons(shown_q.reply_markup)

    hidden_q = Query(world.broker, f"editfield:{world.hidden}:description:0:s:a")
    asyncio.run(feat_listings._prompt_edit_field(hidden_q, world.hidden, "description", "0", "s:a", ctx))
    assert all(text != "Lấy từ bài đăng" for text, _ in _buttons(hidden_q.reply_markup))

    press_q = Query(world.broker, f"postdesc:{world.shown}")
    asyncio.run(feat_write.on_post_use_as_description(SimpleNamespace(callback_query=press_q), ctx))
    assert world.preview in press_q.text
    assert ("✅ Thay mô tả", f"postdescok:{world.shown}") in _buttons(press_q.reply_markup)
