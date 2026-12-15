"""SECSCREEN 15/12: man mini app v3 Cai dat > Thu ky (/settings/secretary, startapp "secretary").

Mau Khanh duyet: ui/mock-secretary-settings-2026-12-15. Phan 1: truong ket noi them vao GET/PUT /api/secretary/auto
(connected, stale_count, fresh_ui). Phan 2: chay tep JS that trong node (khung cua tests/test_v3_n1.py)."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import pytest

import test_v3_n1 as n1
from core import config
from test_secretary_29_11 import A, B, fresh_db  # noqa: F401  (autouse fixture + broker ids)

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
PAGE = "/settings/secretary"


# ----------------------------------------------------------------------------- 1. API
def _connect(broker, can_reply=1, cid="BC-S-1"):
    now = time.time()
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("INSERT INTO business_connections (connection_id, broker_id, user_chat_id, can_reply, created_at, updated_at)"
                     " VALUES (?,?,?,?,?,?)", (cid, broker, broker, can_reply, now, now))
        conn.commit()


def test_api_connection_fields_follow_the_business_connection():
    from webapp import api
    body, status = api.get_secretary_auto(A)
    assert status == 200 and body["connected"] is False and body["stale_count"] == 0 and body["fresh_ui"] is False
    assert body["wait_minutes"] == 5 and "greet_default" in body and body["greet_max"] == 300     # fields the screen reads
    _connect(A, can_reply=0)
    assert api.get_secretary_auto(A)[0]["connected"] is False        # a connection that may not reply is not "active"
    _connect(A, can_reply=1, cid="BC-S-2")
    assert api.get_secretary_auto(A)[0]["connected"] is True
    assert api.get_secretary_auto(B)[0]["connected"] is False        # another broker's connection is not mine


def test_api_stale_count_uses_the_seven_day_rule_and_put_returns_the_same_fields(monkeypatch):
    from db import fresh_ui, secretary_auto
    from webapp import api
    seen = {}

    def fake(broker_id, now, path=None):
        seen["args"] = (broker_id, now)
        return {1, 2, 3}
    monkeypatch.setattr(secretary_auto, "fresh_stale_ids", fake)
    monkeypatch.setattr(fresh_ui, "enabled", lambda path=None: True)
    body = api.get_secretary_auto(A)[0]
    assert body["stale_count"] == 3 and body["fresh_ui"] is True and seen["args"][0] == A
    assert abs(seen["args"][1] - time.time()) < 5
    put, status = api.put_secretary_auto(A, {"scope": {"match": True}})
    assert status == 200 and put["scope"]["match"] is True and put["stale_count"] == 3 and put["connected"] is False


def test_api_stale_count_real_listing_not_confirmed_for_eight_days():
    """Khong gia lap: mot can chua xac nhan 8 ngay duoc dem, can vua xac nhan thi khong."""
    import db
    from webapp import api
    now = time.time()
    old = db.create_listing(A, raw_text="Cho thue 2pn", status="submitted")
    new = db.create_listing(A, raw_text="Cho thue 3pn", status="submitted")
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at=? WHERE id=?", (now - 8 * 86400, old))
        conn.execute("UPDATE tg_listings SET confirmed_at=? WHERE id=?", (now - 3600, new))
        conn.commit()
    assert api.get_secretary_auto(A)[0]["stale_count"] == 1
    assert api.get_secretary_auto(B)[0]["stale_count"] == 0


# ----------------------------------------------------------------------------- 2. man JS
needs_node = n1.needs_node
DATA = {"enabled": True, "wait_minutes": 5, "hours": {"start": "08:00", "end": "21:00"}, "notify_silent": "each",
        "scope": {"greet": True, "ask": True, "match": False}, "greet_text": "", "greet_max": 300,
        "greet_default": {"vi": "Chào {pronoun}, em là {tên MG}, cảm ơn {pronoun} đã nhắn em ạ.", "en": "Hi{name}! Thanks for your message."},
        "wait_min": 1, "wait_max": 120, "notify_modes": ["each", "digest", "errors", "off"], "premium": True, "tier_locked": False,
        "connected": True, "stale_count": 3, "fresh_ui": True}


def scripts(table=None):
    base = n1._v2(*n1.V2_BASE)
    i = [Path(x).name for x in base].index("ui2.js")
    return base[:i] + ([table] if table else []) + base[i:] + n1._v3_scripts() + [str(V3 / "pages-secretary.js")]


def shot(tmp_path, data=None, mode="data", lang="vi", clicks=None, name=None):
    table = None
    if lang == "en":
        from webapp import broker_text
        f = Path(tmp_path) / "i18n-en-sec.js"
        f.write_text(broker_text.js_source(), encoding="utf-8")
        table = str(f)
    replies = {"/api/secretary/auto": data if data is not None else DATA, "/api/profile": {"name": "An", "tier": "premium"}}
    return n1.run(tmp_path, scripts(table), path=PAGE, mode=mode, replies=replies, prefs={"tn3.lang": "en"} if lang == "en" else {},
                  clicks=clicks, name=name or "sec_%s_%s_%s" % (mode, lang, abs(hash(str(data)))))


def text(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


@needs_node
def test_route_registered_and_active_screen_has_every_approved_line(tmp_path):
    r = shot(tmp_path)
    assert any(x[1] == PAGE for x in r["routes"]), r["routes"][-5:]
    t = text(r["html"])
    for want in ("Kết nối", "Chế độ thư ký", "Đã kích hoạt", "Thư ký đang nhận tin nhắn riêng của khách giúp bạn.",
                 "Thư ký dựa vào danh mục cho thuê để gửi căn", "Tự hỏi khách", "Chờ trước khi hỏi", "5 phút", "Khung giờ hỏi ngay",
                 "08:00 – 21:00", "Trong khung giờ này thư ký hỏi khách ngay. Ngoài khung giờ, thư ký chờ 5 phút rồi mới hỏi.",
                 "Thư ký làm gì", "Hỏi nhu cầu", "Câu chào tự soạn", "Câu chào", "Mặc định", "Tự gửi căn hợp",
                 "Khi thư ký không trả lời được", "Báo ngay từng lần", "Tóm tắt cuối ngày", "Chỉ báo lỗi", "Không báo gì."):
        assert want in t, "%r thieu trong: %s" % (want, t[:2500])
    assert "Xác nhận căn còn trống" not in t, "dong chi hien khi Tu gui can bat"
    assert 'aria-checked="true" data-notify="each"' in r["html"] or re.search(r'data-notify="each"', r["html"])
    assert "Mở cài đặt Telegram" not in t and "Nâng cấp Premium" not in t


@needs_node
def test_autosend_on_shows_confirm_row_that_opens_fresh_screen(tmp_path):
    d = dict(DATA, scope={"greet": True, "ask": True, "match": True})
    r = shot(tmp_path, d)
    t = text(r["html"])
    assert "Xác nhận căn còn trống" in t and "3 căn cần xác nhận" in t
    assert re.search(r'data-go="/listings/fresh"', r["html"])
    assert "Xác nhận căn còn trống" not in text(shot(tmp_path, dict(d, fresh_ui=False))["html"])    # man do chua bat thi khong co duong vao
    assert "1 căn cần xác nhận" in text(shot(tmp_path, dict(d, stale_count=1))["html"])


@needs_node
def test_inactive_shows_three_steps_and_two_buttons(tmp_path):
    t = text(shot(tmp_path, dict(DATA, connected=False, hours=None))["html"])
    for want in ("Chưa kích hoạt", "Thư ký chưa nhận được tin nhắn của khách.", "Mở Hồ sơ › Sửa › Automation › Chatbot.",
                 "Dán tên bot TrueNest và cho phép bot trả lời tin nhắn.", "Quay lại đây, trạng thái tự chuyển sang Đã kích hoạt.",
                 "Mở cài đặt Telegram", "Chép tên bot", "Chưa cài", "Chưa cài khung giờ: thư ký luôn chờ 5 phút rồi mới hỏi."):
        assert want in t, "%r thieu: %s" % (want, t[:2500])


@needs_node
def test_free_plan_locks_the_groups_and_upgrade_opens_the_existing_plan_screen(tmp_path):
    r = shot(tmp_path, dict(DATA, tier_locked=True, premium=False, connected=False))
    t = text(r["html"])
    assert "Cần gói Premium" in t and "Nâng cấp Premium" in t and "Gói Miễn phí chưa dùng được chế độ thư ký." in t
    assert re.search(r'data-go="/profile/upgrade"', r["html"])
    assert 'class="sc-dim"' in r["html"] and "Mở cài đặt Telegram" not in t


@needs_node
@pytest.mark.parametrize("mode,probe", [("delay", "Đang tải"), ("network", "Thử lại"), ("401", None)])
def test_loading_network_error_and_expired_session_states(tmp_path, mode, probe):
    r = shot(tmp_path, mode=mode)
    h = r["html"]
    if mode == "delay":
        assert n1.is_loading(h), h[:500]
    elif mode == "network":
        assert n1.has_retry(h) and "Không tải được cài đặt thư ký" in text(h)
    else:
        assert not n1.has_retry(h), "het phien khong co nut Thu lai"
        assert "bot" in text(h).lower() or "hết hạn" in text(h)
    assert "Chế độ thư ký" not in text(h)


@needs_node
def test_empty_reply_shows_empty_state(tmp_path):
    t = text(shot(tmp_path, data={})["html"])
    assert "Chưa có cài đặt thư ký" in t and "Chế độ thư ký" not in t


@needs_node
def test_switch_saves_at_once_with_one_put_and_a_haptic(tmp_path):
    r = shot(tmp_path, clicks=["scope.match"], name="sec_click_match")
    assert r["calls"].count("PUT /api/secretary/auto") == 1, r["calls"]
    assert "select" in r["haptics"] and "success" in r["haptics"]
    r = shot(tmp_path, clicks=["digest"], name="sec_click_digest")
    assert r["calls"].count("PUT /api/secretary/auto") == 1 and "select" in r["haptics"]


@needs_node
@pytest.mark.parametrize("variant", ("active", "inactive", "free"))
def test_english_screen_has_no_vietnamese_left(tmp_path, variant):
    from test_broker_en_03_12 import vietnamese_left, visible
    d = {"active": DATA, "inactive": dict(DATA, connected=False, hours=None),
         "free": dict(DATA, tier_locked=True, premium=False, connected=False)}[variant]
    d = dict(d, scope={"greet": True, "ask": True, "match": True})
    r = shot(tmp_path, d, lang="en", name="sec_en_" + variant)
    left = [x for x in vietnamese_left(r["html"]) if x not in ("Anh", "Chị")]
    assert not left, left[:15]
    t = " | ".join(visible(r["html"]))
    for want in ("Secretary mode", "Wait before asking", "3 listings to confirm", "Notify every time"):
        if variant == "active":
            assert want in t, (want, t[:1500])


# ----------------------------------------------------------------------------- 3. tinh
def test_startapp_settings_row_and_index_wiring():
    router = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    assert "secretary: '/settings/secretary'" in router
    settings = (V3 / "pages-settings.js").read_text(encoding="utf-8")
    assert "to: '/settings/secretary'" in settings
    index = (V3 / "index.html").read_text(encoding="utf-8")
    assert "/static/v3/pages-secretary.js" in index and "'pages-secretary'" in index and "secretary3.css" in index
    assert index.index("pages-settings.js") < index.index("pages-secretary.js")


def test_new_files_follow_the_gate_no_hex_no_telegram_no_fetch():
    for name in ("pages-secretary.js", "secretary3.css"):
        bad = n1._v3_gate_violations(name, (V3 / name).read_text(encoding="utf-8"))
        assert not bad, (name, bad)
    src = (V3 / "pages-secretary.js").read_text(encoding="utf-8")
    assert "window.Telegram" not in src and "location" not in src
    assert "botUsername()" in src and not re.search(r"truenest\w*_?bot", src, re.I), "ten bot lay tu may chu (meta tn-bot), khong viet cung"
    assert "tg://" not in src, "duong tg:// nam o lop boc nen tang (platform.js)"
    plat = (ROOT / "webapp" / "static" / "v2" / "platform.js").read_text(encoding="utf-8")
    assert "tg://settings/edit" in plat and "openTelegramSettings" in plat


def test_page_map_lists_the_screen_with_two_taps():
    doc = (ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")
    assert "/settings/secretary" in doc and "secretary" in doc
