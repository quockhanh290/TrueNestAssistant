"""E2EFIX1: sending never regresses a client's progress."""
import asyncio
import db
import db.send_rules as send_rules
import pytest
import bot
from parity_helpers import bot_call, web_call

BROKER = 91001


@pytest.fixture(autouse=True)
def db_ready():
    db.init_db()


def _listing():
    return db.create_listing(BROKER, status="submitted",
                             parsed={"district": "Son Tra", "bedrooms": 2,
                                     "price_vnd": 9_000_000},
                             photo_file_ids=["p"])


def test_send_preserves_every_status_after_sent():
    db.get_or_create_broker(BROKER, "e2e", "E2E")
    for status in ("viewing", "sent", "pending_viewing", "scheduled", "viewed",
                   "negotiating", "deposited", "contracted", "rented"):
        client = db.create_client(BROKER, name="Khach", status="new")
        if status == "viewing":
            with db.connect() as conn:
                conn.execute("UPDATE clients SET status = ? WHERE id = ?",
                             (status, client))
                conn.commit()
        else:
            db.update_client(client, status=status)
        send_rules.record_sent_to_client(BROKER, client, [_listing()], source="test")
        assert db.get_client(client)["status"] == status


def test_raise_client_status_only_moves_forward():
    db.get_or_create_broker(BROKER, "e2e", "E2E")
    for current, target, expected in (("rented", "scheduled", "rented"),
                                      ("deposited", "viewed", "deposited"),
                                      ("new", "pending_viewing", "pending_viewing")):
        client = db.create_client(BROKER, name="Khach", status=current)
        result = send_rules.raise_client_status(BROKER, client, target)
        assert result["status"] == expected
        assert db.get_client(client)["status"] == expected


def test_cancelled_client_stays_cancelled_in_shared_status_rule():
    db.get_or_create_broker(BROKER, "e2e", "E2E")
    client = db.create_client(BROKER, name="Khach", status="cancelled")
    result = send_rules.raise_client_status(BROKER, client, "pending_viewing")
    # db/send_rules.py:59 — cancelled is a terminal client state.
    assert result["kind"] == "client_cancelled"
    assert result["changed"] is False
    assert db.get_client(client)["status"] == "cancelled"


def test_send_from_new_advances_to_sent():
    db.get_or_create_broker(BROKER, "e2e", "E2E")
    client = db.create_client(BROKER, name="Khach", status="new")
    send_rules.record_sent_to_client(BROKER, client, [_listing()], source="test")
    assert db.get_client(client)["status"] == "sent"


def test_bot_and_web_send_keep_negotiating_status_equal():
    db.get_or_create_broker(BROKER, "e2e", "E2E")
    db.update_broker(BROKER, tier="pro")
    client = db.create_client(BROKER, name="Khach", status="negotiating")
    lid = _listing()

    async def routed(update, ctx):
        ctx.user_data = {"send2client": {"client_id": client,
                                         "selected": [lid], "message": "gui"}}
        await bot.on_callback(update, ctx)

    asyncio.run(bot_call(routed, BROKER, callback="send2client:sent"))
    bot_status = db.get_client(client)["status"]

    db.init_db()
    db.get_or_create_broker(BROKER, "e2e", "E2E")
    db.update_broker(BROKER, tier="pro")
    client = db.create_client(BROKER, name="Khach", status="negotiating")
    lid = _listing()
    status, _ = web_call("POST", "/api/share",
                         {"listing_ids": [lid], "client_id": client}, BROKER)
    assert status == 200
    assert bot_status == db.get_client(client)["status"] == "negotiating"
