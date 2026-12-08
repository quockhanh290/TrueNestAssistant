"""E2EFIX1 closing gate (G5): what passed stays covered, what did not is
left as strict xfail for the cleanup lane E2EFIX1-CLEAN."""
import asyncio
import datetime
from unittest.mock import patch

import pytest

import test_flows  # noqa: F401 -- establishes BOT_DB_PATH before imports
import bot
import db
from db import share as share_db, vntime
from parity_helpers import bot_call
from webapp import share as public_share

BROKER = 93401


@pytest.fixture(autouse=True)
def db_ready():
    db.init_db()
    db.get_or_create_broker(BROKER, "clean", "Clean")
    db.update_broker(BROKER, tier="pro")


def _listing():
    return db.create_listing(BROKER, status="submitted",
                             parsed={"district": "Hải Châu", "bedrooms": 1},
                             photo_file_ids=["p"])


@pytest.mark.parametrize("status", ["rented", "deposited", "negotiating"])
def test_viewing_time_step_through_bot_keeps_a_later_status(status):
    # Owner decision 21/10: client status only goes up, including the bot
    # booking step after "Khách chốt căn này" (feat_sendclient.handle_s2c_datetime).
    client = db.create_client(BROKER, name=status, status=status)
    listing = _listing()

    async def routed(update, ctx):
        ctx.user_data = {"send2client": {"client_id": client,
                                         "awaiting_dt": listing}}
        await bot.on_text(update, ctx)

    outbox = asyncio.run(bot_call(routed, BROKER, text="mai 9h sáng"))
    # feat_sendclient.py handle_s2c_datetime: success reply starts with this.
    assert outbox and outbox[-1]["text"].startswith("Đã đặt lịch xem ✓")
    assert db.get_client(client)["status"] == status


def test_raise_client_status_keeps_legacy_viewing():
    from db import send_rules
    client = db.create_client(BROKER, name="Legacy", status="new")
    with db.connect() as conn:
        conn.execute("UPDATE clients SET status = 'viewing' WHERE id = ?", (client,))
        conn.commit()
    send_rules.raise_client_status(BROKER, client, "pending_viewing")
    assert db.get_client(client)["status"] == "viewing"


def test_send2client_chose_callback_preserves_later_client_statuses():
    """bot.on_callback must use the shared monotonic status rule."""
    listing = _listing()
    clients = {
        status: db.create_client(BROKER, name=status, status=status)
        for status in ("rented", "deposited", "scheduled", "sent")
    }

    assert len(clients) == 4
    for status, client in clients.items():
        async def routed(update, ctx, client_id=client):
            ctx.user_data = {"send2client": {"client_id": client_id,
                                             "cands": [listing], "selected": []}}
            await bot.on_callback(update, ctx)
            # UXFLOW A5 (24/11): tapping a home writes nothing; "Chưa có giờ, lưu căn đã chọn" saves the choice.
            update.callback_query.data = f"send2client:chooselater:{listing}"
            await bot.on_callback(update, ctx)

        outbox = asyncio.run(bot_call(
            routed, BROKER, callback=f"send2client:chose:{listing}"))
        # feat_sendclient.py:s2c_chose: the real callback asks for a time (or "Chưa có giờ").
        assert any("gõ giờ đi xem" in item.get("text", "") for item in outbox), outbox

    # db/client_rules.py: client_status_rank treats scheduled and all later
    # pipeline states as higher than pending_viewing; sent advances to it.
    assert {status: db.get_client(client)["status"] for status, client in clients.items()} == {
        "rented": "rented", "deposited": "deposited", "scheduled": "scheduled",
        "sent": "pending_viewing",
    }


def test_share_booking_for_cancelled_client_keeps_lead_and_status():
    client = db.create_client(BROKER, name="Hủy", status="cancelled")
    listing = _listing()
    token = share_db.create_share_page(BROKER, [listing], client_id=client)
    day = (vntime.today() + datetime.timedelta(days=2)).isoformat()
    with db.connect() as conn:
        conn.execute("DELETE FROM outbox_notifications")
        conn.commit()
    with patch.object(public_share, "_rate_limited", lambda *a, **k: False):
        body, status = public_share.handle_booking(
            token, {"listing_id": listing, "name": "Khách", "phone": "0905123456",
                    "preferred_date": day, "band": "morning",
                    "contact_channel": "call", "consent": True})  # UX-FIX2 §2: bắt chọn buổi
    assert status == 200 and body.get("viewing_id")
    assert db.get_client(client)["status"] == "cancelled"
    notices = [n for n in db.pop_unsent_notifications()
               if n["ntype"] == "booking_created"]
    assert len(notices) == 1
    assert notices[0]["payload"].get("client_cancelled") is True
    assert notices[0]["payload"].get("client_id") == client
