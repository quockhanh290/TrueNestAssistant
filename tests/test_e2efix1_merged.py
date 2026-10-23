"""In-process application of the locked-file E2EFIX1 snippets."""
import asyncio
import inspect
import textwrap
import pytest

import db
import feat_deals
import feat_match
import write_core
from db import share as share_db
from webapp import api_clients_deals


BROKER = 91041
WRITE_CORE_SOURCE = inspect.getsource(write_core.record_deal)
ORIGINAL_WRITE_CORE = write_core.record_deal
ORIGINAL_BOT_DEAL = feat_deals._handle_add_deal
ORIGINAL_API_DEAL = api_clients_deals.create_deal_api
ORIGINAL_DISPATCHER = feat_match.process_outbox_notifications


@pytest.fixture(autouse=True)
def restore_exec_modules(monkeypatch):
    import db.listing_rules as listing_rules
    monkeypatch.setattr(listing_rules, "usable_listing",
                        __import__("db.gate", fromlist=["usable_listing"]).usable_listing)
    monkeypatch.setattr(write_core, "record_deal", ORIGINAL_WRITE_CORE)
    monkeypatch.setattr(feat_deals, "_handle_add_deal", ORIGINAL_BOT_DEAL)
    monkeypatch.setattr(api_clients_deals, "create_deal_api", ORIGINAL_API_DEAL)
    monkeypatch.setattr(feat_match, "process_outbox_notifications", ORIGINAL_DISPATCHER)
    yield


def _listing(status="submitted"):
    return db.create_listing(BROKER, status=status,
                             parsed={"district": "Hai Chau"}, photo_file_ids=["p"])


def _exec_function(module, name, source):
    exec(textwrap.dedent(source), module.__dict__)
    return getattr(module, name)


def _apply_write_core_merge(monkeypatch):
    source = WRITE_CORE_SOURCE
    old = '''        deal_id = db.create_deal(broker_id, client_id=client_id, client_name=client_name,
                                 listing_id=listing_id, commission_vnd=commission_vnd,
                                 closed_at=closed_at, notes=notes)'''
    new = '''        created = db.create_deal(broker_id, client_id=client_id, client_name=client_name,
                                 listing_id=listing_id, commission_vnd=commission_vnd,
                                 closed_at=closed_at, notes=notes, return_result=True)
        deal_id = created["deal_id"]
        listing_rented = bool(created["listing_rented"])'''
    assert old in source
    source = source.replace(old, new, 1)
    old_return = '''return {"ok": False, "kind": "duplicate_deal", "deal_id": None,
                "enqueue_deal_fee_instructions": False}'''
    new_return = '''return {"ok": False, "kind": "duplicate_deal", "deal_id": None,
                "enqueue_deal_fee_instructions": False, "listing_rented": False}'''
    assert old_return in source
    source = source.replace(old_return, new_return, 1)
    old_result = '''"enqueue_deal_fee_instructions": True}'''
    new_result = '''"enqueue_deal_fee_instructions": True,
            "listing_rented": listing_rented}'''
    assert old_result in source
    source = source.replace(old_result, new_result, 1)
    monkeypatch.setattr(write_core, "record_deal",
                        _exec_function(write_core, "record_deal", source))


def _apply_bot_merge(monkeypatch):
    source = inspect.getsource(feat_deals._handle_add_deal)
    needle = '    deal_id = result.get("deal_id")\n'
    addition = '''    if result.get("listing_rented"):
        await update.message.reply_text("Đã chuyển căn sang Đã cho thuê.")
'''
    assert needle in source
    monkeypatch.setattr(
        feat_deals, "_handle_add_deal",
        _exec_function(feat_deals, "_handle_add_deal",
                       source.replace(needle, addition + needle, 1)))


def _apply_api_merge(monkeypatch):
    source = inspect.getsource(api_clients_deals.create_deal_api)
    needle = 'return {"id": result["deal_id"], "commission_vnd": deal.get("commission_vnd"),\n'
    replacement = 'return {"id": result["deal_id"], "listing_rented": bool(result.get("listing_rented")), "commission_vnd": deal.get("commission_vnd"),\n'
    assert needle in source
    monkeypatch.setattr(
        api_clients_deals, "create_deal_api",
        _exec_function(api_clients_deals, "create_deal_api",
                       source.replace(needle, replacement, 1)))


def _apply_dispatcher_merge(monkeypatch):
    source = inspect.getsource(feat_match.process_outbox_notifications)
    anchor = '            elif n["ntype"] == "trial_expiring":\n'
    branch = '''            elif n["ntype"] == "listing_report":
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id and db.get_notify_prefs(broker_id).get("notify_booking", True):
                    listing_id = payload.get("listing_id") or ""
                    await ctx.bot.send_message(
                        chat_id=broker_id,
                        text=payload.get("text_html") or "⚠️ Có báo cáo mới.",
                        parse_mode="HTML",
                        reply_markup=InlineKeyboardMarkup([[
                            InlineKeyboardButton(
                                payload.get("button_text") or "Mở căn",
                                web_app=WebAppInfo(
                                    url=webapp_url("/listings/" + str(listing_id))),
                            )
                        ]]))
'''
    assert anchor in source
    monkeypatch.setattr(
        feat_match, "process_outbox_notifications",
        _exec_function(feat_match, "process_outbox_notifications",
                       source.replace(anchor, branch + anchor, 1)))


def setup_function():
    db.init_db()
    with db.connect() as conn:
        conn.execute("DELETE FROM outbox_notifications")
        conn.commit()
    db.get_or_create_broker(BROKER, "merged", "Merged")


@pytest.mark.xfail(strict=True, reason="E2EFIX1-CLEAN: re-applies a snippet whose anchor is already merged; rewrite on the real path")
def test_write_core_merge_runs_after_listing_transition_failure(monkeypatch):
    _apply_write_core_merge(monkeypatch)
    client = db.create_client(BROKER, name="Closed")
    lid = _listing()
    import db.listing_rules as listing_rules
    original = listing_rules.change_listing_status
    monkeypatch.setattr(
        listing_rules, "change_listing_status",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    result = write_core.record_deal(BROKER, client_id=client, listing_id=lid,
                                    commission_vnd="2tr")
    # write_core.py: merged record_deal result contract.
    assert result["ok"] is True
    assert db.get_client(client)["status"] == "rented"
    assert result["enqueue_deal_fee_instructions"] is True


@pytest.mark.xfail(strict=True, reason="E2EFIX1-CLEAN: re-applies a snippet whose anchor is already merged; rewrite on the real path")
def test_bot_and_web_merge_report_new_and_existing_rental(monkeypatch):
    _apply_write_core_merge(monkeypatch)
    _apply_bot_merge(monkeypatch)
    _apply_api_merge(monkeypatch)
    new_lid = _listing()
    client = db.create_client(BROKER, name="Bot")
    replies = []

    class Message:
        async def reply_text(self, text, **kwargs):
            replies.append(text)

    update = type("Update", (), {
        "effective_user": type("User", (), {"id": BROKER})(),
        "message": Message()})()
    ctx = type("Ctx", (), {"user_data": {}})()
    asyncio.run(feat_deals._handle_add_deal(
        update, ctx, {"client_id": client, "listing_id": new_lid}, "2tr"))
    # feat_deals.py: merged confirmation line.
    assert "Đã chuyển căn sang Đã cho thuê." in replies

    old_lid = _listing(status="rented")
    web_client = db.create_client(BROKER, name="Web")
    body, status = api_clients_deals.create_deal_api(
        BROKER, {"client_id": web_client, "listing_id": old_lid,
                 "commission_amount": "2tr"})
    # webapp/api_clients_deals.py: merged JSON field.
    assert status == 200
    assert body["listing_rented"] is False


def test_dispatcher_merge_sends_exact_report_and_honours_preference(monkeypatch):
    _apply_dispatcher_merge(monkeypatch)
    lid = _listing()
    share_db.create_listing_report("t", lid, BROKER, "price_wrong")
    sent = []

    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text, kwargs))

    ctx = type("Ctx", (), {"bot": Bot()})()
    asyncio.run(feat_match.process_outbox_notifications(ctx, _release_expired=False))
    # db/share.py:276-281: exact escaped broker template.
    assert sent[0][0] == BROKER
    assert sent[0][1] == ("⚠️ <b>Khách báo cáo tin</b>\n\n"
                          "🏠 Hải Châu\nLý do: <b>Giá không đúng</b>")
    # _manual_merge_e2efix1.md:85-88: exact button label.
    assert sent[0][2]["reply_markup"].inline_keyboard[0][0].text == "Mở căn"

    db.set_notify_pref(BROKER, "notify_booking", False)
    lid2 = _listing()
    share_db.create_listing_report("t2", lid2, BROKER, "rented")
    sent.clear()
    asyncio.run(feat_match.process_outbox_notifications(ctx, _release_expired=False))
    assert sent == []
    assert db.pop_unsent_notifications() == []


@pytest.mark.xfail(strict=True, reason="E2EFIX1-CLEAN: re-applies a snippet whose anchor is already merged; rewrite on the real path")
def test_duplicate_merge_result_has_no_rental_flag(monkeypatch):
    _apply_write_core_merge(monkeypatch)
    client = db.create_client(BROKER, name="Dup")
    lid = _listing()
    first = write_core.record_deal(BROKER, client_id=client, listing_id=lid,
                                   commission_vnd="2tr")
    assert first["ok"] is True
    db.set_listing_status(lid, "submitted")
    duplicate = write_core.record_deal(BROKER, client_id=client, listing_id=lid,
                                       commission_vnd="2tr")
    # db/deals.py:135 and write_core.py: merged duplicate branch.
    assert (duplicate["kind"], duplicate["listing_rented"]) == (
        "duplicate_deal", False)
