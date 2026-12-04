"""CONSENTGATE group 5: Zalo / WhatsApp bridge (spec section 7).

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

intake.feat_bridge.handle_bridge_forward(ctx, payload) is driven directly with a recording bot and an application
whose update queue is real. For a broker who must agree: the original is not posted into the chat, no update reaches
the intake queue, ONE T-BRIDGE row goes to bridge_relay_out on that channel (once a Vietnam day), and Telegram gets
T-HOLD with the button. Red today: db.consent does not exist, and the post is fed to intake.
"""
import asyncio
import collections
import pathlib
import sys
import types

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import (  # noqa: E402
    HOUR, L, NEWB, RecBot, count, has_terms_button, new_broker, old_broker, prod, rw, spec_vi, state,
)

POST = "Cho thuê căn hộ 2PN Sơn Trà, giá 12 triệu, gọi 0905111222"


def forward(uid, channel, text=POST):
    """(queued updates, bot) after one bridge_forward lot."""
    feat_bridge = prod("intake.feat_bridge")
    bot = RecBot()

    async def go():
        queue = asyncio.Queue()
        app_ = types.SimpleNamespace(update_queue=queue, user_data=collections.defaultdict(dict), bot=bot)
        ctx = types.SimpleNamespace(application=app_, bot=bot)
        await feat_bridge.handle_bridge_forward(ctx, {"broker_id": uid, "source": channel, "text": text})
        return queue.qsize()

    return asyncio.run(go()), bot


def relays(rw, uid):
    try:
        return rw.q("SELECT channel, text FROM bridge_relay_out WHERE broker_id=? ORDER BY id", uid)
    except Exception:
        return []


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
def test_a_bridge_lot_before_agreeing_is_not_read_and_gets_one_t_bridge(rw, channel):
    new_broker(rw)
    assert state(NEWB) == "required"
    before = count(rw, "intake_events")
    queued, bot = forward(NEWB, channel)
    assert queued == 0, "the lot must not reach the intake"
    assert not any(POST in c["text"] for c in bot.calls), "the original must not be posted into the chat"
    assert count(rw, "intake_events") == before
    assert relays(rw, NEWB) == [{"channel": channel, "text": spec_vi("T-BRIDGE")}]
    holds = [c for c in bot.sends(NEWB) if c["text"] == spec_vi("T-HOLD")]
    assert len(holds) == 1 and has_terms_button(holds[0])


def test_the_second_lot_the_same_day_adds_no_relay(rw):
    new_broker(rw)
    forward(NEWB, "zalo")
    rw.clock.advance(2 * HOUR)
    queued, _bot = forward(NEWB, "zalo")
    assert queued == 0
    assert len(relays(rw, NEWB)) == 1


def test_a_broker_in_grace_goes_through_as_usual(rw):
    old_broker(rw, L)
    queued, bot = forward(L, "zalo")
    assert queued >= 1
    assert spec_vi("T-BRIDGE") not in [r["text"] for r in relays(rw, L)]
