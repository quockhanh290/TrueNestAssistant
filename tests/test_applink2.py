"""APPLINK2 (Khanh 29/11): a broker-bot message that is about one thing opens that thing's
Mini App screen straight away ("có kết quả thì giao sửa luôn"; 28/11 least-effort rule).

Each test is red on main afa3c3db: the button is missing or opens a list / the read-only view.
v3 routes used: /listings/:id/edit (webapp/static/v3/pages-forms-listing.js:551),
/viewings/:id (webapp/static/v3/pages-viewings.js:277), /deals/:id (webapp/static/v3/pages-deals.js:84),
/clients/:id (webapp/static/v3/pages-clients.js:96). v2 has no /viewings/:id, so v2 keeps old buttons.
"""
import asyncio
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from core import config
from tgkit.keyboard_policy import MAX_BUTTONS, ROW_LABEL_LIMIT

BASE = "https://x.example"


@pytest.fixture(autouse=True)
def _schema():
    import db
    db.init_db()            # get_pronoun reads the brokers table (core/utils.py get_pronoun)


@pytest.fixture
def v3(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)


@pytest.fixture
def v2(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v2")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)


def _buttons(markup):
    rows = markup.inline_keyboard if hasattr(markup, "inline_keyboard") else markup
    return [b for row in rows for b in row]


def _apps(markup):
    return [(b.text, b.web_app.url) for b in _buttons(markup) if b.web_app]


def _fits(markup):
    rows = markup.inline_keyboard if hasattr(markup, "inline_keyboard") else markup
    assert len(_buttons(markup)) <= MAX_BUTTONS
    for row in rows:
        for b in row:
            assert len(b.text) <= ROW_LABEL_LIMIT[len(row)], b.text


# ---------------------------------------------------------------- 1. draft card

def _draft(**parsed):
    return {"id": "tg:777", "broker_id": 7, "status": "draft",
            "parsed": {"price_vnd": 13_000_000, "bedrooms": 2, "district": "Sơn Trà", **parsed}}


def test_1_draft_card_opens_edit_form_in_one_tap(v3):
    from core.utils import _confirm_summary
    _text, kb = _confirm_summary(_draft(), pn="anh")
    # core/utils.py _confirm_summary: the card keeps save / highlights / typed edit.
    assert [b.callback_data for b in _buttons(kb) if b.callback_data] == [
        "cfm:save:tg:777", "cfm:add_hl:tg:777", "cfm:edit:tg:777"]
    assert _apps(kb) == [("📱 Sửa trong app", BASE + "/v3/listings/tg:777/edit")]
    _fits(kb)


def test_1_draft_card_with_area_button_still_fits(v3):
    from core.utils import _confirm_summary
    _text, kb = _confirm_summary(_draft(guessed_fields=["district"]), pn="anh")
    assert "cfm:area:tg:777" in [b.callback_data for b in _buttons(kb)]
    assert _apps(kb) == [("📱 Sửa trong app", BASE + "/v3/listings/tg:777/edit")]
    _fits(kb)


def test_1_highlight_stage_has_no_edit_button(v3):
    from core.utils import _confirm_summary
    _text, kb = _confirm_summary(_draft(), pn="anh", hl_stage=True)
    assert _apps(kb) == []


# ---------------------------------------------------------------- 2. quality drop

def test_2_quality_drop_opens_the_edit_form(monkeypatch, v3):
    from reminders import feat_notify
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs", lambda broker: {"notify_quality": True})
    monkeypatch.setattr(feat_notify.db, "get_listing", lambda lid: {"id": lid, "parsed": {"bedrooms": 2}})
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))
    asyncio.run(feat_notify.notify_quality_drop(ctx, 7, "tg:42", 70, 40, ["Thêm ảnh"]))
    kw = sent.await_args.kwargs
    assert kw["chat_id"] == 7
    # reminders/feat_notify.py notify_quality_drop: label kept, target is the form.
    assert _apps(kw["reply_markup"]) == [("✏️ Bổ sung ngay", BASE + "/v3/listings/tg:42/edit")]


# ---------------------------------------------------------------- 3. booking

def _booking(monkeypatch, vid):
    from reminders import feat_notify
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs", lambda broker: {"notify_booking": True})
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))
    asyncio.run(feat_notify.notify_new_booking(ctx, 7, {
        "name": "Mai", "phone": "0906", "listing_id": "legacy-no-table",
        "preferred_date": "2026-10-24", "viewing_id": vid}))
    return sent.await_args.kwargs


def test_3_booking_detail_opens_this_viewing_in_v3(monkeypatch, v3):
    kw = _booking(monkeypatch, "vw:b1")
    assert kw["chat_id"] == 7
    callbacks = [b.callback_data for b in _buttons(kw["reply_markup"]) if b.callback_data]
    assert {"vw:cf:vw:b1", "vw:rs:vw:b1", "vw:dc:vw:b1"} <= set(callbacks)
    assert _apps(kw["reply_markup"]) == [("👀 Xem chi tiết", BASE + "/v3/viewings/vw:b1")]


def test_3_booking_detail_v2_keeps_pending_tab(monkeypatch, v2):
    kw = _booking(monkeypatch, "vw:b2")
    assert _apps(kw["reply_markup"]) == [("👀 Xem chi tiết", BASE + "/v2/viewings?tab=pending")]


def test_3_booking_without_viewing_id_keeps_pending_tab(monkeypatch, v3):
    kw = _booking(monkeypatch, "")
    assert _apps(kw["reply_markup"]) == [("👀 Xem chi tiết", BASE + "/v3/viewings?tab=pending")]


# ---------------------------------------------------------------- 4. viewing reminders

VIEWING_ROW = ("📱 Mở buổi xem trong app", BASE + "/v3/viewings/vw:r1")


@pytest.mark.parametrize("name", ["_feedback_markup", "_tn_happened_markup", "_pre_markup"])
def test_4_viewing_reminders_open_this_viewing(v3, name):
    from reminders import feat_remind_viewings as frv
    kb = getattr(frv, name)("vw:r1")
    assert _apps(kb) == [VIEWING_ROW]
    # the turn-off button stays last (reminders/feat_reminders.off_button).
    assert _buttons(kb)[-1].callback_data == "notify:off:notify_viewing"
    _fits(kb)


@pytest.mark.parametrize("name", ["_feedback_markup", "_tn_happened_markup", "_pre_markup"])
def test_4_viewing_reminders_v2_unchanged(v2, name):
    from reminders import feat_remind_viewings as frv
    assert _apps(getattr(frv, name)("vw:r1")) == []


def test_4_pre_reminder_run_passes_the_viewing(monkeypatch, v3):
    import datetime as dt
    from db import vntime
    from reminders import feat_remind_viewings as frv
    viewing = {"id": "vw:r1", "broker_id": 7, "scheduled_at": time.time() + 3600,
               "client_name": "Mai", "listing_ids": []}
    monkeypatch.setattr(frv.remind_viewings, "pre_viewings", lambda now_ts: [viewing])
    monkeypatch.setattr(frv.remind_viewings, "feedback_viewings", lambda now_ts: [])
    from reminders import feat_reminders   # L3FIX2: frv imports it lazily inside run() (import cycle cut)
    monkeypatch.setattr(feat_reminders, "in_quiet_hours", lambda now: True)
    calls = []

    async def send(kind, broker_id, keys, text, markup, **kw):
        calls.append((kind, broker_id, markup))
        return "sent"

    rs = SimpleNamespace(send=send, dry_run=True)
    asyncio.run(frv.run(rs, dt.datetime.now(vntime.VN_TZ)))
    assert [(k, b) for k, b, _m in calls] == [("viewing_pre", 7)]
    assert _apps(calls[0][2]) == [("Xem lịch trong app", BASE + "/v3/viewings/vw:r1")]   # Khanh 30/11 label


def test_4_saved_viewing_card_opens_it(v3):
    from broker_clients import feat_viewings
    kb = feat_viewings._saved_keyboard("vw:r1")
    assert [b.callback_data for b in _buttons(kb) if b.callback_data] == [
        "vw:del:rs:vw:r1", "vw:del:vw:r1", "menu:back"]
    assert _apps(kb) == [VIEWING_ROW]
    _fits(kb)


# ---------------------------------------------------------------- 5. deal card

def test_5_deal_card_opens_deal_form(v3):
    from broker_clients import feat_deals
    deal = {"id": "dl:9", "client_name": "Mai", "commission_vnd": 5_000_000,
            "closed_at": time.time(), "notes": "", "listing_id": None}
    _text, kb = feat_deals._deal_card_content(7, deal)
    assert _apps(kb) == [("📱 Sửa trong app", BASE + "/v3/deals/dl:9")]
    # typed edits, delete and Back stay; Back stays last.
    assert _buttons(kb)[-1].callback_data == "cms:cur"
    assert "deal:del:dl:9" in [b.callback_data for b in _buttons(kb)]
    _fits(kb)


# ---------------------------------------------------------------- 6. morning tasks

def test_6_client_task_button_opens_client_screen(v3):
    from reminders import feat_remind_backlog
    b = feat_remind_backlog._client_button("cli:5", "Mai", 2)
    assert b.text == "2. Mở"                       # BTNFIT label kept (tests/test_btnfit.py:205)
    assert b.callback_data is None
    assert b.web_app.url == BASE + "/v3/clients/cli:5"


def test_6_morning_brief_keeps_number_on_web_button(v3):
    from db import remind_digests
    from reminders import feat_remind_backlog
    btn = feat_remind_backlog._client_button("cli:5", "Mai", 1)
    out = remind_digests.build_morning_brief(
        "anh", [], [("📌 Việc khách hàng", ["1. Mai đã hơn 3 ngày chưa được liên lạc."])], [btn])
    assert out, "brief must be built"
    _text, specs = out
    web = [s for s in specs if s.get("web_app")]
    assert [(s["text"], s["web_app"].url) for s in web] == [("1. Mở", BASE + "/v3/clients/cli:5")]
