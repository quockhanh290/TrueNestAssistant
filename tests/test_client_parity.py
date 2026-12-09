"""RC1 shared/client checks: bot (part A) and web through the real server (part B)."""
import asyncio
from unittest.mock import patch

import bot
import db
import db.client_rules as rules
from broker_clients import feat_clients
from parity_helpers import bot_call


def setup_function():
    db.init_db()


def broker(uid):
    db.get_or_create_broker(uid, username=f"u{uid}")
    return uid


def test_plan_1_bot_name_limit_red_before():
    uid = broker(801)

    async def add(update, ctx):
        await feat_clients._finish_add_client(update.message, ctx, uid,
            {"name": "x" * 150, "requirements": {}}, "normal", "anh")
    out = asyncio.run(bot_call(add, uid, text="go"))
    assert "100" in out[-1]["text"]
    assert db.count_clients(uid) == 0
    # RED before: monkeypatch validate_client_fields to return [] creates the row.
    # PART B: test_web_name_150_same_refusal_as_bot_and_no_row.


def test_status_no_touch_and_commission_red_before():
    uid = broker(802); cid = db.create_client(uid, name="A")
    before = db.get_client(cid)["last_contact_at"]
    same = rules.set_client_status(uid, cid, "new")
    assert same == {"ok": True, "changed": False, "ask_commission": False}
    assert db.get_client(cid)["last_contact_at"] == before
    result = rules.set_client_status(uid, cid, "rented")
    assert result["changed"] and result["ask_commission"]
    # RED before: monkeypatch clients.touch_contact during same-status call raises.
    # PART B: test_red_web_status_same_row_as_bot_touch_only_on_change.


def test_merge_keeps_existing_budget_and_district_red_before():
    uid = broker(803); cid = db.create_client(uid, name="A", requirements={
        "min_price": 10_000_000, "max_price": 15_000_000, "district": "Sơn Trà"})
    merged = rules.merge_requirements(uid, cid, "1PN")
    assert merged["bedrooms"] == 1 and merged["max_price"] == 15_000_000
    assert merged["district"] == "Sơn Trà"
    # RED before: replacing merge with parse_query loses budget and district.


def test_notes_limit_and_extras():
    assert rules.validate_client_fields({"notes": "x" * 4001}, creating=False)[0].field == "notes"
    assert rules.parse_client_extras("hợp đồng 12 tháng, có mèo")["lease_months"] == 12
    # PART B: test_web_notes_limit_and_type_like_bot.


def test_duplicates_broker_scope_and_cancel_red_before():
    a, b = broker(804), broker(805)
    cid = db.create_client(a, name="An", phone="0905123456")
    assert [c["id"] for c in rules.find_duplicate_clients(a, "+84 905 123 456", "khác")] == [cid]
    assert rules.find_duplicate_clients(b, "0905123456", "An") == []
    assert [c["id"] for c in rules.find_duplicate_clients(a, "", "an")] == [cid]
    assert rules.cancel_client(a, cid)["ok"]
    assert db.get_client(cid)["status"] == "cancelled"
    # RED before: removing broker filter leaks B; using delete_client makes get_client None.


def test_name_lookup_candidates():
    uid = broker(806); cid = db.create_client(uid, name="Lan")
    assert [c["id"] for c in rules.match_clients_by_name(uid, " lan ")] == [cid]


def _button_labels(outbox):
    """Flatten the most recent inline keyboard sent by the mocked bot."""
    for message in reversed(outbox):
        markup = message.get("markup")
        if markup:
            return [button.text for row in markup.inline_keyboard for button in row]
    return []

def _buttons(outbox):
    for message in reversed(outbox):
        markup = message.get("markup")
        if markup:
            return [button for row in markup.inline_keyboard for button in row]
    return []


def _callback(uid, data, seed=None):
    """Route an actual callback through bot.py, optionally seeding its session."""
    async def routed(update, ctx):
        if seed:
            seed(ctx)
        await bot.on_callback(update, ctx)
    return asyncio.run(bot_call(routed, uid, callback=data))


def _text(uid, text, seed=None):
    """Route an actual text message through bot.py, optionally seeding its session."""
    async def routed(update, ctx):
        if seed:
            seed(ctx)
        await bot.on_text(update, ctx)
    return asyncio.run(bot_call(routed, uid, text=text))


def _guided_urgency_state(name, phone):
    return {"step": "urgency", "name": name, "phone": phone,
            "requirements_raw": "2PN Sơn Trà", "requirements": {"bedrooms": 2}}


def _paste_state(name, phone):
    return {"step": "paste_confirm", "parsed": {
        "name": name, "phone": phone, "requirements_raw": "2PN Sơn Trà",
        "requirements": {"bedrooms": 2}, "urgency": "normal"}}


def test_red_duplicate_lookup_called_by_typed_bot_and_choices_work(monkeypatch):
    """RED mutation proof: skipping find_duplicate_clients makes this spy fail."""
    uid = broker(810)
    existing = db.create_client(uid, name="Khách cũ", phone="0905123456")
    real_find = feat_clients.client_rules.find_duplicate_clients
    calls = []

    def find_spy(*args, **kwargs):
        calls.append(args)
        return real_find(*args, **kwargs)

    monkeypatch.setattr(feat_clients.client_rules, "find_duplicate_clients", find_spy)
    outbox = _callback(uid, "clientadd:urg:normal", lambda ctx: ctx.user_data.update(
        adding_client=_guided_urgency_state("Khách mới", "+84 905 123 456")))
    assert calls, "bot typed-add must consult duplicate lookup"
    assert "Vẫn tạo mới" in _button_labels(outbox)
    assert any(existing in (b.callback_data or "") for b in _buttons(outbox))
    assert db.count_clients(uid) == 1

    outbox = _callback(uid, f"client:{existing}:0:a:a", lambda ctx: ctx.user_data.update(
        adding_client={**_guided_urgency_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask"}))
    assert db.count_clients(uid) == 1
    assert "Khách cũ" in outbox[-1]["text"]

    _callback(uid, "clientadd:urg:dup:new", lambda ctx: ctx.user_data.update(
        adding_client={**_guided_urgency_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask", "duplicate_client_id": existing}))
    assert db.count_clients(uid) == 2


def test_bot_paste_duplicate_and_missing_name_flow():
    uid = broker(811)
    existing = db.create_client(uid, name="Khách cũ", phone="0905123456")
    outbox = _callback(uid, "clients:pasteok", lambda ctx: ctx.user_data.update(
        adding_client=_paste_state("Khách mới", "+84 905 123 456")))
    assert "Vẫn tạo mới" in _button_labels(outbox)
    assert any(existing in (b.callback_data or "") for b in _buttons(outbox))
    assert db.count_clients(uid) == 1

    _callback(uid, f"client:{existing}:0:a:a", lambda ctx: ctx.user_data.update(
        adding_client={**_paste_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask"}))
    assert db.count_clients(uid) == 1
    _callback(uid, "clientadd:urg:dup:new", lambda ctx: ctx.user_data.update(
        adding_client={**_paste_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask", "duplicate_client_id": existing}))
    assert db.count_clients(uid) == 2

    missing_uid = broker(812)
    outbox = _callback(missing_uid, "clients:pasteok", lambda ctx: ctx.user_data.update(
        adding_client=_paste_state("", "0905111222")))
    # feat_clients.py paste flow: the missing field requested here is the client's name.
    assert "tên khách" in outbox[-1]["text"].lower()
    assert db.count_clients(missing_uid) == 0
    outbox = _text(missing_uid, "Lan", lambda ctx: ctx.user_data.update(
        adding_client={**_paste_state("", "0905111222"), "step": "name",
                       "paste_missing_name": True}))
    assert db.count_clients(missing_uid) == 0
    assert "Lan" in outbox[-1]["text"]
    _callback(missing_uid, "clients:pasteok", lambda ctx: ctx.user_data.update(
        adding_client=_paste_state("Lan", "0905111222")))
    assert db.count_clients(missing_uid) == 1


def test_bot_duplicate_warning_is_broker_scoped_and_open_only():
    cases = ((813, 814, "new"), (815, 815, "cancelled"), (816, 816, "rented"))
    for uid, owner, status in cases:
        broker(uid)
        broker(owner)
        db.create_client(owner, name="Khách cũ", phone="0905123456", status=status)
        outbox = _callback(uid, "clientadd:urg:normal", lambda ctx: ctx.user_data.update(
            adding_client=_guided_urgency_state("Khách mới", "+84 905 123 456")))
        assert "Dùng khách cũ" not in _button_labels(outbox)
        assert db.count_clients(uid) == (2 if uid == owner else 1)


def test_red_status_bot_only_touches_on_transition_and_prompts_commission(monkeypatch):
    """RED mutation proof: touching directly on every click makes calls == 1 fail."""
    uid = broker(817)
    cid = db.create_client(uid, name="Lan")
    lid = db.create_listing(uid, raw_text="2PN Sơn Trà", photo_file_ids=["photo"],
                            parsed={"bedrooms": 2, "district": "Sơn Trà"},
                            status="submitted")
    db.record_client_choice(cid, lid, broker_id=uid)
    real_touch = db.clients.touch_contact
    calls = []

    def touch_spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real_touch(*args, **kwargs)

    monkeypatch.setattr(db.clients, "touch_contact", touch_spy)
    outbox = _callback(uid, f"client:setstatus:{cid}:rented")
    assert db.get_client(cid)["status"] == "rented"
    assert calls and any("Hoa hồng" in item["text"] for item in outbox)
    before = db.get_client(cid)["last_contact_at"]
    _callback(uid, f"client:setstatus:{cid}:rented")
    assert db.get_client(cid)["last_contact_at"] == before
    assert len(calls) == 1


def test_bot_edit_requirements_preserves_budget_and_district():
    uid = broker(818)
    cid = db.create_client(uid, name="Lan", requirements={
        "min_price": 10_000_000, "max_price": 15_000_000, "district": "Sơn Trà"})
    _text(uid, "1PN", lambda ctx: ctx.user_data.update(
        editing_client={"client_id": cid, "field": "requirements"}))
    client = db.get_client(cid)
    assert client["bedrooms"] == 1
    assert client["budget_min"] == 10_000_000 and client["budget_max"] == 15_000_000
    assert client["district"] == "Sơn Trà"


def test_bot_note_4001_characters_is_refused_without_change():
    uid = broker(819)
    cid = db.create_client(uid, name="Lan")
    db.add_note(cid, "Giữ nguyên")
    before = db.get_client(cid)["notes"]
    outbox = _text(uid, "x" * 4001, lambda ctx: ctx.user_data.update(
        adding_note={"client_id": cid}))
    assert "tối đa 4.000 ký tự" in outbox[-1]["text"]
    assert db.get_client(cid)["notes"] == before


def test_red_delete_bot_uses_cancel_rule_and_keeps_row(monkeypatch):
    """RED mutation proof: replacing cancel_client with delete_client leaves this spy uncalled."""
    uid = broker(820)
    cid = db.create_client(uid, name="Lan")
    real_cancel = feat_clients.client_rules.cancel_client
    calls = []

    def cancel_spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real_cancel(*args, **kwargs)

    monkeypatch.setattr(feat_clients.client_rules, "cancel_client", cancel_spy)
    outbox = _callback(uid, f"client:delconfirm:{cid}")
    assert calls, "delete confirmation must use the cancellation rule"
    assert db.get_client(cid)["status"] == "cancelled"
    # client_rules.cancel_client: a successful cancel is acknowledged to the broker.
    assert "hủy" in outbox[-1]["text"].lower()


# ---------------------------------------------------------------- RC1 PART B (web)
# Every web call below goes through the real HTTP server (parity_helpers.web_call).
# Mutation proofs run in process: a pytest plugin monkeypatches the web module's
# view of the shared rules (web create skipping the duplicate lookup, web update
# touching contact directly, web cancel deleting the row) and the named test fails.

from core import config
from parity_helpers import web_call

# client_choice holds the per-broker setup listing id, not a status effect.
_SKIP_ROW_KEYS = ("id", "broker_id", "created_at", "updated_at", "last_contact_at",
                  "client_choice")


def _stored(cid):
    row = db.get_client(cid)
    return {k: v for k, v in row.items() if k not in _SKIP_ROW_KEYS}


def test_web_name_150_same_refusal_as_bot_and_no_row():
    bot_uid, web_uid = broker(830), broker(831)

    async def add(update, ctx):
        await feat_clients._finish_add_client(update.message, ctx, bot_uid,
            {"name": "x" * 150, "requirements": {}}, "normal", "anh")
    out = asyncio.run(bot_call(add, bot_uid, text="go"))
    bot_errors = rules.validate_client_fields({"name": "x" * 150}, creating=True)
    status, body = web_call("POST", "/api/clients", {"name": "x" * 150}, web_uid)
    assert status == 400, body
    assert (body["field"], body["reason"]) == ("name", "out_of_range")
    assert (bot_errors[0].field, bot_errors[0].reason) == (body["field"], body["reason"])
    assert body["error_vi"] == out[-1]["text"] == rules.client_error_text("name", "out_of_range")
    assert db.count_clients(bot_uid) == db.count_clients(web_uid) == 0


def test_red_web_duplicate_phone_asks_like_bot_then_create_anyway():
    """RED under mutation 'web create skips find_duplicate_clients'."""
    bot_uid, web_uid = broker(832), broker(833)
    bot_old = db.create_client(bot_uid, name="Khách cũ", phone="0905123456")
    web_old = db.create_client(web_uid, name="Khách cũ", phone="0905123456")

    outbox = _callback(bot_uid, "clientadd:urg:normal", lambda ctx: ctx.user_data.update(
        adding_client=_guided_urgency_state("Khách mới", "+84 905 123 456")))
    assert "Vẫn tạo mới" in _button_labels(outbox)
    assert any(bot_old in (b.callback_data or "") for b in _buttons(outbox))

    status, body = web_call("POST", "/api/clients",
                            {"name": "Khách mới", "phone": "+84 905 123 456"}, web_uid)
    assert status == 409, body
    assert body["error"] == "duplicate_client"
    assert body["error_vi"] == outbox[-1]["text"]
    assert body["candidates"] == [{"id": web_old, "name": "Khách cũ",
                                   "phone": "0905123456", "status": "new",
                                   "status_vi": "Mới",
                                   "row_text": rules.duplicate_client_row(db.get_client(web_old))}]
    assert db.count_clients(bot_uid) == db.count_clients(web_uid) == 1

    # Name only (no phone) is a duplicate too; another broker's client is not.
    status, body = web_call("POST", "/api/clients", {"name": "khách cũ"}, web_uid)
    assert (status, body.get("error")) == (409, "duplicate_client"), body
    status, body = web_call("POST", "/api/clients",
                            {"name": "Khách mới", "phone": "0905123456"}, broker(834))
    assert status == 201, body

    status, body = web_call("POST", "/api/clients",
                            {"name": "Khách mới", "phone": "0905123456",
                             "duplicate_action": "new"}, web_uid)
    assert status == 201, body
    assert db.count_clients(web_uid) == 2
    _callback(bot_uid, "clientadd:urg:dup:new", lambda ctx: ctx.user_data.update(
        adding_client={**_guided_urgency_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask", "duplicate_client_id": bot_old}))
    assert db.count_clients(bot_uid) == 2

    status, body = web_call("POST", "/api/clients",
                            {"name": "Khách", "duplicate_action": "maybe"}, web_uid)
    assert (status, body["field"], body["reason"]) == (400, "duplicate_action", "not_allowed")


def _rented_ready(uid):
    cid = db.create_client(uid, name="Lan")
    lid = db.create_listing(uid, raw_text="2PN Sơn Trà", photo_file_ids=["photo"],
                            parsed={"bedrooms": 2, "district": "Sơn Trà"},
                            status="submitted")
    db.record_client_choice(cid, lid, broker_id=uid)
    return cid


def test_red_web_status_same_row_as_bot_touch_only_on_change():
    """RED under mutation 'web update calls touch_contact directly'."""
    bot_uid, web_uid = broker(835), broker(836)
    bot_cid, web_cid = _rented_ready(bot_uid), _rented_ready(web_uid)
    bot_before = db.get_client(bot_cid)["last_contact_at"]
    web_before = db.get_client(web_cid)["last_contact_at"]

    outbox = _callback(bot_uid, f"client:setstatus:{bot_cid}:rented")
    status, body = web_call("PUT", f"/api/client/{web_cid}",
                            {"fields": {"status": "rented"}}, web_uid)
    assert status == 200, body
    assert any("Hoa hồng" in item["text"] for item in outbox)
    assert body["ask_commission"] is True and body["updated"] == ["status"]
    assert body["client"]["status_vi"] == "Đã thuê"
    assert _stored(bot_cid) == _stored(web_cid)
    assert db.get_client(bot_cid)["last_contact_at"] != bot_before
    assert db.get_client(web_cid)["last_contact_at"] != web_before

    bot_after = db.get_client(bot_cid)["last_contact_at"]
    web_after = db.get_client(web_cid)["last_contact_at"]
    _callback(bot_uid, f"client:setstatus:{bot_cid}:rented")
    status, body = web_call("PUT", f"/api/client/{web_cid}",
                            {"fields": {"status": "rented"}}, web_uid)
    assert status == 200, body
    assert (body["updated"], body["ask_commission"]) == ([], False)
    assert db.get_client(bot_cid)["last_contact_at"] == bot_after
    assert db.get_client(web_cid)["last_contact_at"] == web_after
    assert _stored(bot_cid) == _stored(web_cid)

    # A change to a non-commission status does not ask; contracted asks.
    status, body = web_call("PUT", f"/api/client/{web_cid}",
                            {"fields": {"status": "negotiating", "urgency": "urgent"}},
                            web_uid)
    assert status == 200, body
    assert body["ask_commission"] is False
    assert set(body["updated"]) == {"status", "urgency"}
    status, body = web_call("PUT", f"/api/client/{web_cid}",
                            {"fields": {"status": "contracted"}}, web_uid)
    assert (status, body["ask_commission"]) == (200, True)


def test_web_legacy_viewing_reads_but_cannot_be_written_and_labels_are_shared():
    uid = broker(837)
    cid = db.create_client(uid, name="Lan")
    status, body = web_call("PUT", f"/api/client/{cid}",
                            {"fields": {"status": "viewing"}}, uid)
    assert (status, body["field"], body["reason"]) == (400, "status", "legacy_status")
    assert db.get_client(cid)["status"] == "new"
    import sqlite3
    conn = sqlite3.connect(config.DB_PATH)  # an old row written before RC1
    try:
        conn.execute("UPDATE clients SET status = 'viewing' WHERE id = ?", (cid,))
        conn.commit()
    finally:
        conn.close()
    status, body = web_call("GET", f"/api/client/{cid}", None, uid)
    assert status == 200 and body["status_vi"] == "Đang xem"
    expected = [{"status": s, "label": rules.CLIENT_STATUS_LABEL[s]}
                for s in rules._WRITABLE_STATUSES]
    assert body["statuses"] == expected
    status, body = web_call("GET", "/api/clients", None, uid)
    assert body["statuses"] == expected
    assert body["clients"][0]["status_vi"] == rules.CLIENT_STATUS_LABEL["viewing"]


def test_web_notes_limit_and_type_like_bot():
    uid = broker(838)
    cid = db.create_client(uid, name="Lan")
    db.add_note(cid, "Giữ nguyên")
    before = db.get_client(cid)["notes"]
    status, body = web_call("POST", f"/api/client/{cid}/notes", {"note": "x" * 4001}, uid)
    assert (status, body["field"], body["reason"]) == (400, "notes", "out_of_range")
    assert body["error_vi"] == rules.client_error_text("notes", "out_of_range")
    assert "tối đa 4.000 ký tự" in body["error_vi"]
    status, body = web_call("POST", f"/api/client/{cid}/notes", {"note": 5}, uid)
    assert (status, body["field"], body["reason"]) == (400, "notes", "bad_type")
    assert db.get_client(cid)["notes"] == before
    status, body = web_call("POST", f"/api/client/{cid}/notes", {"note": "x" * 4000}, uid)
    assert status == 200, body


def test_red_web_cancel_keeps_row_and_is_idempotent():
    """RED under mutation 'web delete removes the row'."""
    uid, other = broker(839), broker(840)
    cid = db.create_client(uid, name="Lan")
    status, body = web_call("POST", f"/api/client/{cid}/cancel", {}, uid)
    assert status == 200, body
    assert (body["cancelled"], body["changed"]) == (True, True)
    assert db.get_client(cid) is not None
    assert db.get_client(cid)["status"] == "cancelled"
    assert body["client"]["status_vi"] == "Đã hủy"
    status, body = web_call("POST", f"/api/client/{cid}/cancel", {}, uid)
    assert (status, body["changed"]) == (200, False)
    status, body = web_call("POST", f"/api/client/{cid}/cancel", {}, other)
    assert status == 404
    assert db.get_client(cid)["status"] == "cancelled"


# ---------------------------------------------------------------- RC2 (cancelled clients)

def test_rc2_status_picker_excludes_cancel_and_status_write_refuses_it():
    bot_uid, web_uid = broker(841), broker(842)
    bot_cid = db.create_client(bot_uid, name="Lan")
    web_cid = db.create_client(web_uid, name="Lan")

    outbox = _callback(bot_uid, f"client:status:{bot_cid}")
    assert "Đã hủy" not in _button_labels(outbox)
    status, body = web_call("GET", f"/api/client/{web_cid}", None, web_uid)
    assert status == 200 and "cancelled" not in [s["status"] for s in body["statuses"]]

    outbox = _callback(bot_uid, f"client:setstatus:{bot_cid}:cancelled")
    status, body = web_call("PUT", f"/api/client/{web_cid}",
                            {"fields": {"status": "cancelled"}}, web_uid)
    assert status == 400 and body["error"] == "use_cancel"
    assert outbox[-1]["text"] == body["error_vi"] == rules.CANCEL_VIA_CANCEL_TEXT
    assert db.get_client(bot_cid)["status"] == db.get_client(web_cid)["status"] == "new"


def test_red_rc2_reopen_bot_and_web_same_row(monkeypatch):
    """RED under mutation 'reopen writes rented instead of new'."""
    bot_uid, web_uid = broker(843), broker(844)
    bot_cid = db.create_client(bot_uid, name="Lan", phone="0905123456",
                               requirements={"district": "Sơn Trà"})
    web_cid = db.create_client(web_uid, name="Lan", phone="0905123456",
                               requirements={"district": "Sơn Trà"})
    rules.cancel_client(bot_uid, bot_cid)
    rules.cancel_client(web_uid, web_cid)
    outbox = _callback(bot_uid, f"client:delconfirm:{bot_cid}:reopen")
    status, body = web_call("POST", f"/api/client/{web_cid}/reopen", {}, web_uid)
    assert status == 200 and body["reopened"] is True
    # client_rules.reopen_client: the bot acknowledges the reopen transition.
    assert "mở lại" in outbox[-1]["text"].lower()
    assert _stored(bot_cid) == _stored(web_cid)
    assert db.get_client(bot_cid)["status"] == "new"


def test_rc2_reopen_non_cancelled_refused_on_bot_and_web():
    bot_uid, web_uid = broker(845), broker(846)
    bot_cid = db.create_client(bot_uid, name="Lan")
    web_cid = db.create_client(web_uid, name="Lan")
    bot_result = rules.reopen_client(bot_uid, bot_cid, source="bot")
    status, body = web_call("POST", f"/api/client/{web_cid}/reopen", {}, web_uid)
    assert bot_result["kind"] == body["error"] == "not_cancelled"
    assert status == 400
    assert db.get_client(bot_cid)["status"] == db.get_client(web_cid)["status"] == "new"


def test_red_rc2_cancelled_viewing_and_deal_refused_without_rows(monkeypatch):
    """RED under mutation removing record_deal's cancelled-client guard."""
    uid = broker(847)
    cid = db.create_client(uid, name="Lan")
    rules.cancel_client(uid, cid)
    before_viewings = db.list_viewings(uid, limit=100)
    before_deals = db.list_deals(uid, limit=100)
    scheduled_at = __import__("time").time() + 600
    result = __import__("listings.write_core", fromlist=["x"]).schedule_viewing(
        uid, client_id=cid, scheduled_at=scheduled_at)
    status, body = web_call("POST", "/api/deals",
                            {"client_id": cid, "commission_amount": "1tr"}, uid)
    assert result["kind"] == body["error"] == "client_cancelled"
    assert result["text_vi"] == body["error_vi"] == rules.CLIENT_CANCELLED_REFUSAL_TEXT
    assert status == 400
    assert db.list_viewings(uid, limit=100) == before_viewings
    assert db.list_deals(uid, limit=100) == before_deals

    status, body = web_call("POST", "/api/viewings",
                            {"client_id": cid, "scheduled_at": scheduled_at}, uid)
    assert (status, body["error"], body["error_vi"]) == (
        400, "client_cancelled", rules.CLIENT_CANCELLED_REFUSAL_TEXT)
    assert db.list_viewings(uid, limit=100) == before_viewings


def test_rc2_cancelled_bot_card_reopens_and_hides_write_actions():
    uid = broker(848)
    cid = db.create_client(uid, name="Lan")
    rules.cancel_client(uid, cid)
    outbox = _callback(uid, f"client:{cid}:0:a:a")
    labels = _button_labels(outbox)
    assert "Mở lại khách" in labels
    assert not any(text in " ".join(labels)
                   for text in ("Đặt lịch", "Ghi nhận giao dịch", "Gửi tin"))
