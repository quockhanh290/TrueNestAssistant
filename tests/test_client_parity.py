"""RC1 shared/client-bot checks. Web assertions for RC1 part B are marked below."""
import asyncio
from unittest.mock import patch

import bot
import db
import db.client_rules as rules
import feat_clients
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
    # PART B: POST /api/clients must assert (name, out_of_range), 400, no row.


def test_status_no_touch_and_commission_red_before():
    uid = broker(802); cid = db.create_client(uid, name="A")
    before = db.get_client(cid)["last_contact_at"]
    same = rules.set_client_status(uid, cid, "new")
    assert same == {"ok": True, "changed": False, "ask_commission": False}
    assert db.get_client(cid)["last_contact_at"] == before
    result = rules.set_client_status(uid, cid, "rented")
    assert result["changed"] and result["ask_commission"]
    # RED before: monkeypatch clients.touch_contact during same-status call raises.
    # PART B: PUT rented returns ask_commission; repeated PUT preserves contact time.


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
    # PART B: notes 4,001 chars must return 400 and leave notes unchanged.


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
    assert {"Dùng khách cũ", "Vẫn tạo mới"} <= set(_button_labels(outbox))
    assert db.count_clients(uid) == 1

    outbox = _callback(uid, "clientadd:urg:dup:use", lambda ctx: ctx.user_data.update(
        adding_client={**_guided_urgency_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask", "duplicate_client_id": existing}))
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
    assert {"Dùng khách cũ", "Vẫn tạo mới"} <= set(_button_labels(outbox))
    assert db.count_clients(uid) == 1

    _callback(uid, "clientadd:urg:dup:use", lambda ctx: ctx.user_data.update(
        adding_client={**_paste_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask", "duplicate_client_id": existing}))
    assert db.count_clients(uid) == 1
    _callback(uid, "clientadd:urg:dup:new", lambda ctx: ctx.user_data.update(
        adding_client={**_paste_state("Khách mới", "0905123456"),
                       "duplicate_action": "ask", "duplicate_client_id": existing}))
    assert db.count_clients(uid) == 2

    missing_uid = broker(812)
    outbox = _callback(missing_uid, "clients:pasteok", lambda ctx: ctx.user_data.update(
        adding_client=_paste_state("", "0905111222")))
    assert outbox[-1]["text"] == "Tên khách là gì ạ?"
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
    assert outbox[-1]["text"] == "Em đã chuyển khách sang Đã huỷ rồi ạ."
