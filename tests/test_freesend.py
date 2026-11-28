"""FREESEND acceptance (round 0, written by the gate; Codex must not edit it).

Spec: .coord/freesend/spec.md.  Owner decision 08/11 (memory project-copylink-tplen-decisions-08-11):
the Free plan has NO send limit any more.  This replaces "Free sends 10 per month" of 30/10
(memory project-tier-decisions-30-10).  Every trace goes: no counting, no refusal (no 402), no
"out of sends" sentence, no "x/10" line in the mini app or the bot, no Premium hint tied to sending.
Every other Free/Premium difference stays (a few guards at the end).

Bot and web go through the real handlers (planrules harness: bot.on_callback with fake Telegram
objects, webapp/server.py Handler on 127.0.0.1 port 0).  Each test runs on a temporary SQLite file;
never touches broker_bot.db, port 8765 or Telegram.  Meaning, not whole sentences (G10).
"""
import _layout  # reorg: topic dirs on sys.path
import pathlib
import re
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
ROOT = _HERE.parent
sys.path.insert(0, str(_HERE / "acceptance" / "planrules"))
from test_planrules import (  # noqa: E402,F401
    h, FREE, PREM, stored, setup_sender, prefill_month, share_count, web_share, tap_safe,
    cb_list, texts, gated_bot, web_gated, web_ok, sql,
)

# A counted-send sentence in any language form we have used: "hết 10 lượt gửi", "3/10 lượt",
# "hạn mức ... tháng sau", "nâng cấp để gửi tiếp".
QUOTA_TEXT = re.compile(r"lượt gửi|hết\s+\d*\s*lượt|\d+\s*/\s*\d+\s*lượt|hạn mức|nâng cấp để gửi", re.I)


def _all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _all_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _all_strings(v)


def _no_quota_words(obj):
    return [s for s in _all_strings(obj) if QUOTA_TEXT.search(s)]


def _buttons(out):
    return [(getattr(b, "text", "") or "", getattr(b, "callback_data", "") or "")
            for e in out for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]


def _bot_send(h, uid, cid, lid):
    """Real bot path: Gửi tin cho khách -> pick one listing -> Xong -> language.  Returns every screen."""
    screens = []
    out, exc = tap_safe(h, uid, f"send2client:start:{cid}")
    assert exc is None, exc
    screens += out
    calls = cb_list(out)
    toggle = f"send2client:toggle:{lid}"
    if toggle not in calls:
        return screens, False
    out, exc = tap_safe(h, uid, toggle)
    assert exc is None, exc
    screens += out
    out, exc = tap_safe(h, uid, "send2client:done")
    assert exc is None, exc
    screens += out
    langs = [c for c in cb_list(out) if c.startswith("send2client:lang:")]
    if langs:
        out, exc = tap_safe(h, uid, "send2client:lang:vi" if "send2client:lang:vi" in langs else langs[0])
        assert exc is None, exc
        screens += out
    return screens, True


# =========================================================================== 1. web /api/share
@pytest.mark.parametrize("already", [10, 49])
def test_1_free_web_share_after_many_sends_this_month_succeeds(h, already):
    """The 11th and the 50th send of the month: 200 and one new page each (main: 402 send_quota_exhausted)."""
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, already)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (already, code, body)
    assert share_count(h, FREE) == already + 1
    assert body.get("token") or body.get("url"), body
    assert not _no_quota_words(body), body


def test_1b_free_web_share_five_listings_after_fifty_sends(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = [h.listing(uid=FREE) for _ in range(5)]
    prefill_month(h, FREE, ids[0], 50)
    code, body = web_share(h, FREE, ids, cid)
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 51                                  # one send = one page, not five


def test_1c_free_picker_and_preview_open_after_fifty_sends(h):
    """GET /api/send/listings, /api/send/clients and POST /api/send/preview never refuse for a count."""
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 50)
    for method, path, body in (("GET", f"/api/send/listings?client_id={cid}", None),
                               ("GET", "/api/send/listings", None),
                               ("GET", "/api/send/clients", None),
                               ("POST", "/api/send/preview", {"listing_ids": [lid], "client_id": cid})):
        code, out = h.web(method, path, body, uid=FREE)
        assert code == 200, (path, code, out)
        assert not _no_quota_words(out), (path, _no_quota_words(out))


# =========================================================================== 2. web /api/share/prepare
@pytest.mark.parametrize("already", [10, 49])
def test_2_free_prepare_share_after_many_sends_succeeds(h, monkeypatch, already):
    import api
    calls = []
    monkeypatch.setattr(api, "_telegram_api",
                        lambda method, payload: (calls.append(method) or {"id": "prep-1"}, None))
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, already)
    code, body = h.web("POST", "/api/share/prepare", {"listing_ids": [lid], "client_id": cid}, uid=FREE)
    assert code == 200, (already, code, body)
    assert body.get("id") == "prep-1" and body.get("url"), body
    assert calls == ["savePreparedInlineMessage"], calls
    assert share_count(h, FREE) == already + 1
    assert not _no_quota_words(body), body


# =========================================================================== 3. bot
@pytest.mark.parametrize("already", [10, 49])
def test_3_free_bot_send_after_many_sends_opens_the_picker_and_creates_the_page(h, already):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, already)
    screens, opened = _bot_send(h, FREE, cid, lid)
    assert opened, ("picker did not open", texts(screens))            # main: refusal "đã dùng hết 10 lượt gửi"
    assert not gated_bot(screens), texts(screens)
    assert share_count(h, FREE) == already + 1, texts(screens)
    assert not [t for t in texts(screens) if QUOTA_TEXT.search(t)], texts(screens)


def test_3b_bot_send_from_the_client_listing_button_after_fifty_sends(h):
    """client:send:<client>:<listing> (bot.py, send from a matched listing) runs send_refusal too."""
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 50)
    out, exc = tap_safe(h, FREE, f"client:send:{cid}:{lid}")
    assert exc is None, exc
    assert not [t for t in texts(out) if QUOTA_TEXT.search(t)], texts(out)
    # BWFIX2 G (28/11): "Gửi N" composes the message at once (no re-opened picker).
    assert "send2client:copy" in cb_list(out), (texts(out), cb_list(out))


def test_3c_no_premium_hint_on_the_send_button_or_in_the_send_flow(h):
    """'📤 Gửi tin cho khách 💎' (feat_clients._client_detail_kb) ties a Premium sign to sending: gone."""
    from broker_clients import feat_clients
    lid, cid = setup_sender(h, FREE, "free")
    client = db_client(h, cid)
    kb = feat_clients._client_detail_kb(client, 0, "a", "a")
    send = [b.text for row in kb.inline_keyboard for b in row
            if (b.callback_data or "").startswith("send2client:start")]
    assert send, "the client screen lost its send button"
    assert not any("💎" in t or "Premium" in t for t in send), send
    prefill_month(h, FREE, lid, 50)
    screens, opened = _bot_send(h, FREE, cid, lid)
    assert opened, texts(screens)
    shown = texts(screens) + [t for t, _ in _buttons(screens)]
    assert not any("💎" in t or "Premium" in t or "nâng cấp" in t.lower() for t in shown), shown
    assert not any(c.startswith("premium:") for _, c in _buttons(screens)), _buttons(screens)


def db_client(h, cid):
    import db
    return db.get_client(cid)


# =========================================================================== 4. bot = web
@pytest.mark.parametrize("already", [0, 9, 10, 30])
def test_4_bot_equals_web_at_every_count(h, already):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, already)
    before = share_count(h, FREE)
    screens, bot_open = _bot_send(h, FREE, cid, lid)
    after_bot = share_count(h, FREE)
    code, body = web_share(h, FREE, [lid], cid)
    assert bot_open is True and code == 200, (already, bot_open, code, body, texts(screens))
    assert after_bot == before + 1 and share_count(h, FREE) == before + 2


# =========================================================================== 5. no trace left in the code
def _product_files():
    files = [p for p in _layout.root_py(ROOT, "*.py")]
    files += list((ROOT / "db").glob("*.py"))
    files += list((ROOT / "webapp").glob("*.py"))
    files += list((ROOT / "webapp" / "static" / "v2").glob("*.js"))
    return [p for p in files if p.is_file()]


TRACE = re.compile(r"send_quota|FREE_SENDS_PER_MONTH|lượt gửi")


def test_5_no_send_counter_left_in_product_code():
    """No counter, no refusal kind, no setting, no 'lượt gửi' sentence in bot, server or mini app."""
    hits = []
    for p in _product_files():
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if TRACE.search(line):
                hits.append(f"{p.relative_to(ROOT)}:{n}: {line.strip()[:100]}")
    assert not hits, "\n".join(hits)


def test_5b_mini_app_has_no_counted_send_line():
    """Static JS: no 'x/y lượt' pill or 'còn N lượt' line tied to sending (send2client / share / gửi)."""
    hits = []
    for p in (ROOT / "webapp" / "static" / "v2").glob("*.js"):
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            counted = re.search(r"lượt", line) and re.search(r"remaining|limit|used|/\s*'|'/'", line)
            if counted and re.search(r"send2client|sends?\b|gửi", line):
                hits.append(f"{p.name}:{n}: {line.strip()[:120]}")
            if re.search(r"send_quota|quota_exhausted|sends_left|sends_used", line):
                hits.append(f"{p.name}:{n}: {line.strip()[:120]}")
            if p.name == "pages-more.js" and "send2client" in line:     # the trial-count rows (còn x/y lượt)
                hits.append(f"{p.name}:{n}: send2client in the counted trial rows: {line.strip()[:100]}")
    assert not hits, "\n".join(hits)


def test_5c_admin_settings_no_longer_list_the_free_send_count(h):
    """The admin screen is built from db.settings.describe(): the 'Lượt gửi gói Miễn phí' row goes.
    An old stored row in the settings table stays (data kept) and breaks nothing."""
    from db import settings
    sql(h, "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, "
           "updated_at REAL NOT NULL, updated_by INTEGER NOT NULL)")
    sql(h, "INSERT OR REPLACE INTO settings(key, value, updated_at, updated_by) VALUES (?, ?, 0, 1)",
        ("FREE_SENDS_PER_MONTH", "10"))
    settings._invalidate(None)
    items = settings.describe()
    keys = {i["key"] for i in items}
    assert "FREE_SENDS_PER_MONTH" not in keys, sorted(keys)
    assert not [i for i in items if QUOTA_TEXT.search((i.get("label_vi") or "") + (i.get("help_vi") or ""))]
    assert settings.get("PERSONAL_TRIAL_DAYS") == 14                      # neighbours still read fine
    assert sql(h, "SELECT value FROM settings WHERE key = 'FREE_SENDS_PER_MONTH'")[0]["value"] == "10"


def test_5d_old_share_pages_are_kept(h):
    """Stopping the count deletes nothing: last month's and this month's pages stay in share_pages."""
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 12)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 13


# =========================================================================== 6. other Free/Premium differences stay
@pytest.mark.parametrize("who", ["premium", "free"])
def test_6_premium_and_free_both_send_after_fifty(h, who):
    lid, cid = setup_sender(h, PREM, who)
    prefill_month(h, PREM, lid, 50)
    code, body = web_share(h, PREM, [lid], cid)
    assert code == 200, (who, code, body)


def test_6b_five_listing_cap_per_send_is_unchanged(h):
    """Free and Premium: at most 5 listings in one send (400 too_many), count or no count."""
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = [h.listing(uid=FREE) for _ in range(6)]
    code, body = web_share(h, FREE, ids, cid)
    assert code == 400 and body.get("error") == "too_many", (code, body)


def test_6c_free_still_cannot_create_a_custom_template(h):
    """Templates you write yourself stay Premium (30/10 table), bot rule untouched by FREESEND."""
    stored(h, FREE, "free")
    code, body = h.web("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui can nay nhe"}, uid=FREE)
    assert web_gated(code, body), (code, body)
    stored(h, PREM, "premium")
    code, body = h.web("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui can nay nhe"}, uid=PREM)
    assert web_ok(code), (code, body)


def test_6d_premium_only_bot_features_stay_closed_for_free(h):
    """Natural-language search stays Premium in the bot; the cross-broker trial still counts 3 uses."""
    stored(h, FREE, "free")
    out = h.text(FREE, "tìm tin 2PN Sơn Trà dưới 12 triệu")
    assert gated_bot(out), texts(out)
    from db import trial
    assert trial.TRIAL_LIMITS.get("xbroker_match") == 3
