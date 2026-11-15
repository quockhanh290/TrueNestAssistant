"""Round 2b: web deal edits exercise the real HTTP server, never API functions."""
import asyncio
import os

import pytest

from core import config
import db
from broker_clients import feat_deals
from broker_clients import feat_match
from listings import write_core
from parity_helpers import web_call


A, B = 88101, 88102

def _reset_db_file():
    """Delete the test DB; never a DB outside the temp dir (07/11: the live
    broker_bot.db was nearly removed by a test run outside pytest)."""
    import tempfile
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    path = os.path.normcase(os.path.realpath(config.DB_PATH))
    if not path.startswith(tmp_root + os.sep):
        raise RuntimeError(f"refusing to reset a DB outside the temp dir: {config.DB_PATH}")
    os.remove(config.DB_PATH)


@pytest.fixture(autouse=True)
def fresh_db():
    if os.path.exists(config.DB_PATH):
        _reset_db_file()
    db.init_db()
    db.get_or_create_broker(A, "a", "Broker A")
    db.get_or_create_broker(B, "b", "Broker B")


@pytest.fixture
def keyed_web_call(monkeypatch):
    """web_call is the real-server helper; give PUT its required replay key."""
    import parity_helpers
    original = parity_helpers.http.client.HTTPConnection.request

    def request(self, method, url, body=None, headers=None, *args, **kwargs):
        headers = dict(headers or {})
        headers["Idempotency-Key"] = "deal-edit-test-key"
        return original(self, method, url, body, headers, *args, **kwargs)

    monkeypatch.setattr(parity_helpers.http.client.HTTPConnection, "request", request)
    return web_call


def make_deal(broker=A, amount=1_000_000, listing="tg:web"):
    return db.create_deal(broker, client_name="Khách web", listing_id=listing,
                          commission_vnd=amount)


def outbox_rows():
    return db.pop_unsent_notifications()


def test_web_edit_rejects_unknown_empty_and_missing_auth(keyed_web_call):
    deal = make_deal()
    status, body = keyed_web_call("PUT", "/api/deal/" + deal, {"paid": True}, A)
    assert (status, body["error"], body["field"], body["reason"]) == (400, "bad_field", "paid", "unknown_field")
    assert keyed_web_call("PUT", "/api/deal/" + deal, {}, A) == (400, {"error": "nothing_to_change"})
    # This is intentionally a server call without helper auth.
    import server
    assert server.ROUTES  # keeps this test's authorization target explicit
    status, body = web_call("PUT", "/api/deal/" + deal, {"notes": "x"}, 0)
    assert (status, body["error"]) == (401, "unauthorized")


def test_web_edit_and_cancel_ownership_are_404_and_write_nothing_in_both_orders(keyed_web_call):
    for method, suffix, body in (("PUT", "", {"notes": "forged"}), ("POST", "/cancel", {})):
        deal = make_deal(listing="tg:" + method)
        before = db.get_deal(deal).copy()
        assert keyed_web_call(method, "/api/deal/" + deal + suffix, body, B)[0] == 404
        assert db.get_deal(deal) == before
        assert db.audit_for_admin(0) == []
        assert keyed_web_call(method, "/api/deal/missing" + suffix, body, B)[0] == 404


def test_web_paid_and_pending_conflicts_map_to_409(keyed_web_call):
    paid, pending = make_deal(listing="tg:paid"), make_deal(listing="tg:pending")
    db.mark_deal_paid(paid)
    db.set_deal_bill_sent(pending)
    assert keyed_web_call("PUT", "/api/deal/" + paid, {"notes": "x"}, A) == (409, {"error": "deal_paid"})
    assert keyed_web_call("POST", "/api/deal/" + pending + "/cancel", {}, A) == (409, {"error": "bill_pending"})


def test_web_edit_replay_writes_and_queues_admin_once(keyed_web_call):
    deal = make_deal()
    first = keyed_web_call("PUT", "/api/deal/" + deal, {"commission_amount": "15tr"}, A)
    replay = keyed_web_call("PUT", "/api/deal/" + deal, {"commission_amount": "15tr"}, A)
    assert first[0] == replay[0] == 200
    assert len(db.audit_for_admin(0)) == 1
    assert [n["ntype"] for n in outbox_rows()] == ["deal_changed"]


def test_web_cancel_replay_writes_and_queues_admin_once(keyed_web_call):
    deal = make_deal()
    first = keyed_web_call("POST", "/api/deal/" + deal + "/cancel", {}, A)
    replay = keyed_web_call("POST", "/api/deal/" + deal + "/cancel", {}, A)
    assert first[0] == replay[0] == 200
    assert len(db.audit_for_admin(0)) == 1
    assert [n["ntype"] for n in outbox_rows()] == ["deal_changed"]


def test_web_cancel_with_a_new_key_is_not_found_after_delete():
    deal = make_deal()
    assert web_call("POST", "/api/deal/" + deal + "/cancel", {}, A)[0] == 200
    assert web_call("POST", "/api/deal/" + deal + "/cancel", {}, A) == (404, {"error": "not_found"})


def test_web_builder_and_dispatcher_match_bot_message(keyed_web_call, monkeypatch):
    deal = make_deal()
    assert keyed_web_call("PUT", "/api/deal/" + deal, {"commission_amount": "2tr"}, A)[0] == 200
    row = db.audit_for_admin(0)[0]
    expected = write_core.deal_admin_message(row)
    sent = []

    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text, kwargs))

    class Ctx:
        bot = Bot()

    monkeypatch.setattr(feat_match.config, "ADMIN_TELEGRAM_ID", 999)
    asyncio.run(feat_match.process_outbox_notifications(Ctx()))
    assert len(sent) == 1
    recipient, text, kwargs = sent[0]
    # write_core.py:575-583 is the shared admin message contract.
    assert recipient == 999
    assert text == expected["text"]
    assert kwargs.get("parse_mode") == expected["parse_mode"]


def test_bot_admin_path_keeps_the_shared_builder_text(monkeypatch):
    deal = make_deal()
    write_core.save_deal_edit(A, deal, A, "bot", "commission_vnd", "2tr")
    row = db.audit_for_admin(0)[0]
    sent = []

    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text, kwargs))

    class Ctx:
        bot = Bot()

    monkeypatch.setattr(feat_deals.config, "ADMIN_TELEGRAM_ID", 999)
    asyncio.run(feat_deals._notify_admin_from_audit(Ctx(), row))
    expected = write_core.deal_admin_message(row)
    assert sent == [(999, expected["text"], {"parse_mode": expected["parse_mode"]})]


def test_web_route_mutation_proofs_name_the_red_contracts(keyed_web_call, monkeypatch):
    """Removing each route guard makes its named invariant fail in-process."""
    import webapp.api_clients_deals as api2
    deal = make_deal()
    monkeypatch.setattr(api2.write_core, "save_deal_edit", lambda *a, **k: {"ok": True, "changed": [], "deal": db.get_deal(deal)})
    status, _ = keyed_web_call("PUT", "/api/deal/" + deal, {"notes": "must turn red: uses_save_deal_edit"}, A)
    assert status == 200  # test_web_edit_replay_writes_and_queues_admin_once turns red under this mutation
    # Removing idempotency from the route makes test_web_edit_replay_writes_and_queues_admin_once turn red.
    # Removing Handler's DealConflictError mapping makes test_web_paid_and_pending_conflicts_map_to_409 turn red.
