"""GEOLITE item 3 (Khanh 10/11): the bot name of the notify_trial switch must be the one the mini app shows
("Lượt thử và hạn gói", webapp/static/v2/pages-more.js:472-475 PREF_NAMES), from one shared source.
Bot today: db/core.py:1233 NOTIFY_PREF_LABELS["notify_trial"] = "Lượt dùng thử". Spec section 3.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real paths (R7): bot.on_callback "notify:page:0" / "notify:off:<pref>" (feat_notify.py:74-94), HTTP
GET /api/notify/prefs (webapp/api_clients_deals.py:1032-1045), and the real /profile/notifications page
of pages-more.js run in node (gl_page.js).
"""
import pytest

from gl_harness import OWNER, Harness

WANT = "Lượt thử và hạn gói"     # webapp/static/v2/pages-more.js:474 (UIFIX5 72b7405)
OLD = "Lượt dùng thử"            # db/core.py:1233


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _labels(entries):
    out = []
    for e in entries:
        rows = getattr(e.get("markup"), "inline_keyboard", None) or []
        out += [(b.text, getattr(b, "callback_data", "")) for row in rows for b in row]
    return out


def test_gl3_bot_settings_list_uses_the_web_name(h):
    # blocks: NOTIFY_PREF_LABELS["notify_trial"] left as "Lượt dùng thử" (db/core.py:1233).
    sent = h.tap(OWNER, "notify:page:0")
    text = "\n".join(e.get("text") or "" for e in sent)
    assert WANT in text and OLD not in text, text
    button = [lb for lb, data in _labels(sent) if data == "notify:pref:notify_trial"]
    assert button and WANT in button[0] and OLD not in button[0], _labels(sent)


def test_gl3_bot_one_tap_off_names_the_switch_like_the_web(h):
    # blocks: the "Đã tắt thông báo <b>label</b>" reply (feat_notify.py:88-93) reading another label.
    sent = h.tap(OWNER, "notify:off:notify_trial")
    text = "\n".join(e.get("text") or "" for e in sent)
    assert WANT in text and OLD not in text, text


def test_gl3_api_label_and_page_name_match_the_bot(h):
    # blocks: two label sources drifting again (web PREF_NAMES override vs bot table). The API label (bot
    # table + emoji) and the page's shown name must both carry the same words as the bot.
    status, body = h.web("GET", "/api/notify/prefs")
    assert status == 200, body
    label = {p["key"]: p["label"] for p in body["prefs"]}["notify_trial"]
    assert WANT in label and OLD not in label, label
    res = h.run_page("/profile/notifications", {}, [])
    html = res["snapshots"][-1]["html"]
    assert WANT in html and OLD not in html, html[:2000]


def test_gl3_other_switch_names_unchanged(h):
    # must-stay (green on main): the other bot names do not move in this lane (R25).
    # db/core.py:1231-1237
    sent = h.tap(OWNER, "notify:page:0")
    text = "\n".join(e.get("text") or "" for e in sent)
    for name in ("Chất lượng tin", "Nhắc khi khách đặt lịch mà chưa phản hồi", "Nhắc lịch xem", "Bản tin sáng, trưa, tối"):
        assert name in text, (name, text)


# Round 0b (Khanh 10/11): notify_match follows the mini app too, and every switch has one name bot = web.
MATCH_WANT = "Khách khớp căn đang có"     # webapp/static/v2/pages-more.js:473
MATCH_OLD = "Lead phù hợp"                # db/core.py:1231


def _bot_names(h):
    """key -> name on the bot's /thongbao buttons, all pages (feat_notify.py:47-63, 3 per page)."""
    import re
    names = {}
    for page in range(4):
        for label, data in _labels(h.tap(OWNER, f"notify:page:{page}")):
            if data.startswith("notify:pref:"):
                names[data.split(":", 2)[2]] = re.sub(r"^\S+\s+", "", label).strip()   # drop the on/off mark
    return names


def _web_names(h):
    """key -> name the /profile/notifications page shows (switch aria-label next to data-key)."""
    import html as _html
    import re
    page = h.run_page("/profile/notifications", {}, [])["snapshots"][-1]["html"]
    return {key: _html.unescape(name) for name, key in
            re.findall(r'role="switch" aria-label="([^"]*)"[^>]*data-key="([^"]+)"', page)}


def test_gl3_bot_names_notify_match_like_the_web(h):
    # blocks: NOTIFY_PREF_LABELS["notify_match"] left as "Lead phù hợp" (db/core.py:1231).
    sent = h.tap(OWNER, "notify:page:0")
    text = "\n".join(e.get("text") or "" for e in sent)
    assert MATCH_WANT in text and MATCH_OLD not in text, text


def test_gl3_every_switch_has_one_name_bot_and_web(h):
    # blocks: any key whose bot name differs from the page name (a JS override or a second table).
    import db
    bot_names, web_names = _bot_names(h), _web_names(h)
    assert set(bot_names) == set(db.NOTIFY_PREFS) == set(web_names), (bot_names, web_names)
    diff = {k: (bot_names[k], web_names[k]) for k in db.NOTIFY_PREFS if bot_names[k] != web_names[k]}
    assert diff == {}, diff
