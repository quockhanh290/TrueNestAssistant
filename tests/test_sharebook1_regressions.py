"""SHAREBOOK1 round-two regressions."""
from contextlib import closing
import datetime as dt
import asyncio
import re
import sqlite3
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import webapp.share as share
import share_html_helpers as H
from db import viewings, vntime


_BOOKING_DAY = vntime.today() + dt.timedelta(days=3)
_BOOKING_DATE = _BOOKING_DAY.isoformat()
_BOOKING_DISPLAY_DATE = viewings._share_date_text(_BOOKING_DATE)


def _body(date=_BOOKING_DATE, note="s\u00e1ng th\u1ee9 6, chi\u1ec1u 3h", listing_id="lid-1"):
    return {"name": "Lan", "phone": "0905123456", "listing_id": listing_id,
            "preferred_date": date, "note": note,
            "band": "morning", "contact_channel": "call", "consent": True}  # UX-FIX2 §2: bắt chọn buổi (ngày + buổi hợp lệ)


@pytest.fixture(autouse=True)
def fresh_share_db(monkeypatch, tmp_path):
    from core import config
    import db
    path = str(tmp_path / "sharebook1.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path=path)
    with share._rate_lock:
        share._rate_hits.clear()


def _patch_open_page(monkeypatch):
    monkeypatch.setattr(share.vntime, "today", lambda: dt.date(2026, 10, 21))
    monkeypatch.setattr(share.db, "get_share_page",
                        lambda token, bump_view=False: {
                            "broker_id": 7, "client_id": None,
                            "listing_ids": ["lid-1"]})
    monkeypatch.setattr(share.db, "get_listing",
                        lambda lid: {"id": lid, "status": "submitted", "parsed": {}})


def _freeze_clock(monkeypatch, moment):
    """The /s/ band rule reads time.time(); freeze it with the same instant the test patches elsewhere."""
    monkeypatch.setattr(time, "time", lambda: moment.timestamp())


def test_past_date_is_refused_in_vietnam_time_before_writer(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (ngày đã qua nay bị luật ngày+buổi chặn: band_out_of_range, không tới writer).
    _patch_open_page(monkeypatch)
    _freeze_clock(monkeypatch, dt.datetime(2026, 10, 21, 9, 0, tzinfo=vntime.VN_TZ))
    called = []
    monkeypatch.setattr(share.share_db, "create_share_booking_with_pending",
                        lambda *args, **kwargs: called.append(True))
    result, status = share.handle_booking("tok", _body(date="2026-10-20"))
    assert status == 400
    assert result["error"] == "band_out_of_range"
    assert called == []


def test_today_is_accepted(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (hôm nay nhận khi buổi còn cách >= 4 giờ: 09:00 + buổi tối).
    _patch_open_page(monkeypatch)
    _freeze_clock(monkeypatch, dt.datetime(2026, 10, 21, 9, 0, tzinfo=vntime.VN_TZ))
    monkeypatch.setattr(share.share_db, "create_share_booking_with_pending",
                        lambda *args, **kwargs: {"ok": False, "booking_id": "sb:x", "booking_code": "TN-X",
                                                 "pending": {"kind": "duplicate"}})
    result, status = share.handle_booking("tok-today", {**_body(date="2026-10-21"), "band": "evening"})
    assert status == 200 and result["duplicate"]


def test_vietnam_midnight_uses_clock_source_not_host_date(monkeypatch):
    import db.vntime as vntime_module
    now = dt.datetime(2026, 10, 22, 0, 1, tzinfo=vntime_module.VN_TZ)
    monkeypatch.setattr(vntime_module, "now", lambda: now)
    # UX-FIX2 §2: bắt chọn buổi (luật ngày+buổi đọc time.time(), nên đồng hồ chung đã qua nửa đêm VN).
    monkeypatch.setattr(time, "time", lambda: now.timestamp())
    monkeypatch.setattr(share.db, "get_share_page",
                        lambda token, bump_view=False: {"broker_id": 7,
                            "client_id": None, "listing_ids": ["lid-1"]})
    monkeypatch.setattr(share.db, "get_listing",
                        lambda lid: {"id": lid, "status": "submitted", "parsed": {}})
    called = []
    monkeypatch.setattr(share.share_db, "create_share_booking_with_pending",
                        lambda *args, **kwargs: called.append(True))
    result, status = share.handle_booking("tok-midnight", _body(date="2026-10-21"))
    assert status == 400
    assert result["error"] == "band_out_of_range"
    assert called == []


def test_rejection_is_client_safe_and_does_not_pass_broker_text(monkeypatch):
    _patch_open_page(monkeypatch)
    monkeypatch.setattr(
        share.share_db, "create_share_booking_with_pending",
        lambda *args, **kwargs: {"ok": False, "booking_id": None,
                                  "pending": {"kind": "bad_time",
                                               "reason": "in_the_past",
                                               "text_vi": "Anh ch\u1ecdn gi\u1edd kh\u00e1c."}})
    result, status = share.handle_booking("tok-reject", _body())
    assert status == 400
    assert "Anh " not in result["error_vi"]
    assert "Kh\u00e1ch n\u00e0y" not in result["error_vi"]


def test_too_far_date_has_its_own_client_reason_through_real_writer(monkeypatch):
    import db
    from db import vntime
    db.get_or_create_broker(7, "sharebook1-too-far", "Sharebook1")
    lid = db.create_listing(7, status="submitted", parsed={"building_name": "Hiyori"})
    token = db.create_share_page(7, [lid])
    fixed = dt.datetime(2026, 10, 21, 9, 0, tzinfo=vntime.VN_TZ)
    monkeypatch.setattr(vntime, "now", lambda: fixed)
    monkeypatch.setattr(time, "time", lambda: fixed.timestamp())
    result, status = share.handle_booking(token, _body(date="2027-10-23", listing_id=lid))
    assert status == 400
    # UX-FIX2 §2: bắt chọn buổi (quá xa nay bị luật cửa sổ 7 ngày chặn trước writer; vẫn là câu dành cho khách).
    assert result["error_vi"] == "Chỉ đặt được trong 7 ngày tới."


def test_not_found_listing_has_client_reason_through_real_writer(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    import db
    db.get_or_create_broker(7, "sharebook1-gone", "Sharebook1")
    lid = db.create_listing(7, status="rented", parsed={"building_name": "Hiyori"})
    token = db.create_share_page(7, [lid])
    result, status = share.handle_booking(token, _body(date=_BOOKING_DATE, listing_id=lid))
    assert status == 400
    # webapp/share.py:1015-1017 is the public listing-gone branch.
    assert result["error_vi"] == "Tin này không còn khả dụng. Anh/chị liên hệ trực tiếp môi giới giúp em nhé."


def test_writer_not_found_branch_has_client_reason(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    import db
    db.get_or_create_broker(7, "sharebook1-owner", "Sharebook1")
    db.get_or_create_broker(8, "sharebook1-foreign", "Foreign")
    lid = db.create_listing(8, status="submitted", parsed={"building_name": "Hiyori"})
    token = db.create_share_page(7, [lid])
    result, status = share.handle_booking(token, _body(date=_BOOKING_DATE, listing_id=lid))
    assert status == 400
    # write_core.py:247-249 is the real ownership/not_found branch.
    assert result["error_vi"] == "Tin này không còn khả dụng. Anh/chị liên hệ trực tiếp môi giới giúp em nhé."


def test_impossible_date_is_client_safe_400(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    _patch_open_page(monkeypatch)
    result, status = share.handle_booking("tok-invalid", _body(date="2026-02-30"))
    assert status == 400
    assert "kh\u00f4ng h\u1ee3p l\u1ec7" in result["error_vi"]


def test_negotiating_and_deposited_listings_are_allowed_and_status_is_queued(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    _patch_open_page(monkeypatch)
    queued = []
    monkeypatch.setattr(share.share_db, "create_share_booking_with_pending",
                        lambda *args, **kwargs: {"ok": True, "booking_id": "sb:x",
                                                 "booking_code": "TN-X",
                                                 "pending": {"viewing_id": "vw-x"}})
    monkeypatch.setattr(share.viewings_db, "update_viewing", lambda *args, **kwargs: None)
    monkeypatch.setattr(share.deals_db, "deal_listing_label", lambda broker, deal: "2PN Hiyori")
    monkeypatch.setattr(share.db, "queue_notification", lambda *args: queued.append(args))
    for listing_status in ("negotiating", "deposited"):
        monkeypatch.setattr(share.db, "get_listing",
                            lambda lid, s=listing_status: {"id": lid, "status": s, "parsed": {}})
        result, status = share.handle_booking("tok-" + listing_status, _body())
        assert status == 200 and result["ok"]
        assert queued[-1][2]["listing_status"] == listing_status
        # webapp/share.py: the queued label carries both the bedroom count and listing name.
        label = queued[-1][2]["listing_label"]
        assert "2PN" in label and "Hiyori" in label


def test_unavailable_listing_has_its_own_reason(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    _patch_open_page(monkeypatch)
    monkeypatch.setattr(share.db, "get_listing",
                        lambda lid: {"id": lid, "status": "rented", "parsed": {}})
    result, status = share.handle_booking("tok-rented", _body())
    assert status == 400
    assert "kh\u00f4ng c\u00f2n kh\u1ea3 d\u1ee5ng" in result["error_vi"]


def test_note_is_kept_without_internal_code_and_outbox_has_broker_fields(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    import db
    db.get_or_create_broker(7, "sharebook1-note", "Sharebook1")
    lid = db.create_listing(7, status="submitted",
                            parsed={"bedrooms": 2, "building_name": "Sunrise Tower"})
    token = db.create_share_page(7, [lid])
    queued = []
    monkeypatch.setattr(share.db, "queue_notification", lambda *args: queued.append(args))
    result, status = share.handle_booking(
        token, _body(listing_id=lid, note="s\u00e1ng th\u1ee9 6, chi\u1ec1u 3h"))
    assert status == 200 and result["ok"]
    row = db.get_viewing(result["viewing_id"])
    # db/viewings.py:146-152 sanitizes legacy shared notes on broker reads.
    assert row["notes"] == (
        "\u0110\u1eb7t t\u1eeb trang chia s\u1ebb\ns\u00e1ng th\u1ee9 6, chi\u1ec1u 3h\n"
        "Kh\u00e1ch ch\u01b0a ch\u1ecdn gi\u1edd, b\u1ea1n g\u1ecdi kh\u00e1ch \u0111\u1ec3 ch\u1ed1t gi\u1edd.")
    assert "sb:" not in row["notes"]
    payload = queued[0][2]
    # webapp/share.py:1037-1045 defines the broker outbox payload.
    assert payload["note"] == "s\u00e1ng th\u1ee9 6, chi\u1ec1u 3h"
    assert payload["display_date"] == _BOOKING_DISPLAY_DATE
    # db/listing_rules.py:15 canonical broker label keeps kind and building, separated by a middle dot.
    label = payload["listing_label"]
    assert "2PN" in label and "Sunrise Tower" in label and " · " in label
    assert "time_to_agree" not in payload


def test_non_string_note_is_dropped(monkeypatch):
    # UX-FIX2 §2: bắt chọn buổi (_body mang sẵn ngày + buổi hợp lệ).
    _patch_open_page(monkeypatch)
    queued = []
    monkeypatch.setattr(share.share_db, "create_share_booking_with_pending",
                        lambda *args, **kwargs: {"ok": True, "booking_id": "sb:x",
                                                 "booking_code": "TN-X",
                                                 "pending": {"viewing_id": "vw-x"}})
    monkeypatch.setattr(share.viewings_db, "update_viewing", lambda *args, **kwargs: None)
    monkeypatch.setattr(share.deals_db, "deal_listing_label", lambda broker, deal: "2PN Hiyori")
    monkeypatch.setattr(share.db, "queue_notification", lambda *args: queued.append(args))
    result, status = share.handle_booking("tok-nonstring", {**_body(), "note": ["3h"]})
    assert status == 200 and result["ok"]
    assert queued[0][2]["note"] == ""


def test_legacy_viewing_note_is_sanitized_only_when_read(monkeypatch, tmp_path):
    import db
    from db import viewings
    path = str(tmp_path / "legacy.db")
    db.init_db(path=path)
    vid = viewings.create_viewing(7, client_name="Lan", path=path,
                                  notes="\u0110\u1eb7t t\u1eeb trang chia s\u1ebb: sb:abcdef123456")
    row = viewings.get_viewing(vid, path=path)
    assert row["notes"] == "\u0110\u1eb7t t\u1eeb trang chia s\u1ebb"
    with closing(sqlite3.connect(path)) as conn, conn:
        raw = conn.execute("select notes from viewings where id=?", (vid,)).fetchone()[0]
    assert raw.endswith("sb:abcdef123456")


def test_legacy_label_without_listing_table_falls_back_to_canonical_name_and_notifies(
        monkeypatch, tmp_path):
    from core import config
    from reminders import feat_notify
    path = str(tmp_path / "empty-label.db")
    sqlite3.connect(path).close()
    monkeypatch.setattr(config, "DB_PATH", path)
    # db/viewings.py:68-99 is the merged broker formatter and missing-table fallback.
    lines = viewings.format_share_booking_lines({
        "broker_id": 7, "listing_id": "legacy-no-table", "name": "Mai",
        "phone": "0906", "preferred_date": "2026-10-24"})
    # db/listing_rules.py:63 defines the canonical no-information fallback.
    assert any("Căn chưa đủ thông tin" in line for line in lines)
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs",
                        lambda broker: {"notify_booking": True})
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))

    async def run():
        await feat_notify.notify_new_booking(ctx, 7, {
            "name": "Mai", "phone": "0906", "listing_id": "legacy-no-table",
            "preferred_date": "2026-10-24", "viewing_id": "vw:empty"})
    asyncio.run(run())

    # db/viewings.py:68-99 is the broker notification formatter and fallback.
    kwargs = sent.await_args.kwargs
    assert kwargs["chat_id"] == 7
    assert kwargs["parse_mode"] == "HTML"
    assert "Căn chưa đủ thông tin" in kwargs["text"]


def test_legacy_label_with_unknown_name_never_prints_bare_question_mark(
        monkeypatch):
    import db.deals as deals_module
    import db.listings as listings_module
    import db.viewings as viewing_module
    monkeypatch.setattr(deals_module, "deal_listing_label",
                        lambda broker_id, deal: "1PN ?")
    monkeypatch.setattr(listings_module, "get_listing",
                        lambda listing_id: {"parsed": {}})
    # db/viewings.py:97-112 must replace an unusable '?' label with the canonical fallback.
    lines = viewing_module.format_share_booking_lines({
        "broker_id": 7, "listing_id": "legacy-unknown", "name": "Mai",
        "phone": "0906", "preferred_date": "2026-10-24"})
    listing_lines = [line for line in lines if line.startswith("🏠 ")]
    assert len(listing_lines) == 1
    assert "?" not in listing_lines[0] and "Căn chưa đủ thông tin" in listing_lines[0]


def test_notification_formatter_is_safe_and_has_legacy_date_fallback():
    plain = viewings.format_share_booking_lines({"name": "Lan", "phone": "0905",
        "preferred_date": "2026-10-24", "listing_label": "2PN <Hiyori>"})
    assert any("Th\u1ee9 7, 24/10" in line for line in plain)
    assert not any("Ghi ch\u00fa:" in line for line in plain)
    noted = viewings.format_share_booking_lines({"name": "<Lan>", "phone": "0905",
        "display_date": "Th\u1ee9 7, 24/10", "listing_label": "<Hiyori>",
        "note": "<script>alert(1)</script>", "listing_status": "negotiating"})
    joined = "\n".join(noted)
    assert "&lt;Hiyori&gt;" in joined and "&lt;script&gt;" in joined
    assert "<script>" not in joined
    assert "\u0111ang \u0111\u00e0m ph\u00e1n" in joined


def test_legacy_outbox_payload_gets_short_listing_label(monkeypatch):
    import db
    db.get_or_create_broker(7, "sharebook1-label", "Sharebook1")
    lid = db.create_listing(7, status="submitted",
                            parsed={"bedrooms": 2, "building_name": "Hiyori"})
    lines = viewings.format_share_booking_lines({"broker_id": 7, "listing_id": lid,
        "name": "Lan", "phone": "0905", "preferred_date": "2026-10-24"})
    # db/listing_rules.py:15 canonical broker label preserves the bedroom count and building.
    assert any("2PN" in line and "Hiyori" in line and " · " in line for line in lines)


def test_legacy_outbox_without_booking_id_still_shows_phone():
    """Commit 13075be2: a pre-Q1-B outbox payload has no booking_id and keeps its visible phone."""
    from reminders import feat_notify
    text, _rows = feat_notify.build_booking_message(7, {
        "name": "Legacy", "phone": "0900", "listing_label": "Legacy Tower",
        "preferred_date": "2026-10-24", "viewing_id": "vw:legacy"})
    assert "0900" in text


def test_manual_notify_merge_handles_new_and_legacy_payloads(monkeypatch):
    from reminders import feat_notify
    from db import viewings
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs",
                        lambda broker: {"notify_booking": True})
    monkeypatch.setattr(feat_notify.db, "get_listing", lambda listing_id: {
        "parsed": {"building_name": "<Legacy Tower>"}})

    async def run():
        await feat_notify.notify_new_booking(ctx, 7, {
            "name": "Lan", "phone": "0905", "listing_id": "tg:new",
            "listing_label": "2PN Hiyori", "listing_status": "negotiating",
            "display_date": "Th\u1ee9 7, 24/10", "note": "s\u00e1ng 3h",
            "viewing_id": "vw:new"})
        await feat_notify.notify_new_booking(ctx, 7, {
            "name": "Mai", "phone": "0906", "listing_id": "tg:legacy",
            "preferred_date": "2026-10-24", "viewing_id": "vw:old"})
    asyncio.run(run())
    assert sent.await_count == 2
    new_kwargs = sent.await_args_list[0].kwargs
    old_kwargs = sent.await_args_list[1].kwargs
    # db/viewings.py:68 is the exact merged notification template.
    expected_new = "\n".join(viewings.format_share_booking_lines({
        "broker_id": 7, "name": "Lan", "phone": "0905", "listing_id": "tg:new",
        "listing_label": "2PN Hiyori", "listing_status": "negotiating",
        "display_date": "Th\u1ee9 7, 24/10", "note": "s\u00e1ng 3h",
        "viewing_id": "vw:new"}))
    expected_old = "\n".join(viewings.format_share_booking_lines({
        "broker_id": 7, "name": "Mai", "phone": "0906", "listing_id": "tg:legacy",
        "listing_label": "<Legacy Tower>", "preferred_date": "2026-10-24",
        "viewing_id": "vw:old"}))
    # feat_notify.py:203-205 keeps the broker recipient and HTML mode.
    assert new_kwargs["chat_id"] == 7
    assert new_kwargs["parse_mode"] == "HTML"
    assert new_kwargs["text"] == expected_new
    assert old_kwargs["chat_id"] == 7
    assert old_kwargs["parse_mode"] == "HTML"
    assert old_kwargs["text"] == expected_old
    for kwargs, viewing_id in ((new_kwargs, "vw:new"), (old_kwargs, "vw:old")):
        rows = kwargs["reply_markup"].inline_keyboard
        assert rows[0][0].callback_data == "vw:cf:" + viewing_id
        assert rows[0][1].callback_data == "vw:rs:" + viewing_id
        assert rows[0][2].callback_data == "vw:dc:" + viewing_id
        assert rows[1][0].web_app.url.endswith("/viewings?tab=pending")


def test_page_date_picker_uses_vietnam_today_and_survives_intl_failure():
    # Q6 (RENTERUI1): the date input is replaced by 7 days x 3 slots, so the old checks on the
    # PAGE_JS date code (timeZone / input.min / try-catch) moved to acceptance RENTERUI1.  What
    # stays here: a live listing still offers the booking form fields.
    import db
    db.get_or_create_broker(7, "sharebook1-form", "Sharebook1")
    lid = db.create_listing(7, status="submitted", parsed={"building_name": "Hiyori"})
    token = db.create_share_page(7, [lid])
    html, status = share.render_share_page(token)
    assert status == 200
    for tag, field in (("input", "name"), ("input", "phone"), ("textarea", "note")):
        assert re.search(rf'<{tag}[ ][^>]*name="{field}"', html), field
