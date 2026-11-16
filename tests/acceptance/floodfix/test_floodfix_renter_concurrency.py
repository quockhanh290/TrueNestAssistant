"""FLOODFIX 2 (Khanh duyet 16/11): bot khach xu ly song song theo tung nguoi, giong bot moi gioi.

So do staging 16/11: bot khach xu ly tuan tu moi update (khong co concurrent_updates); mot nguoi don tin
(AI ~2-3 giay/tin) lam moi khach khac cho sau tung tin cua nguoi do. Quyet dinh: dung
core.concurrency.PerUserUpdateProcessor nhu bot moi gioi: tin cua cung mot nguoi van tuan tu, nguoi khac
khong phai cho.

Test chay bo phat update that cua PTB (Application._update_fetcher -> update_processor -> process_update ->
nhom -1 bo chan tin don -> MessageHandler on_text) tren app dung boi feat_renter.build_application; chi
on_text duoc thay bang ban gia cham de do thu tu va do tre.
"""
import asyncio
import datetime as dt
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rawdesc"))

import pytest  # noqa: E402
from telegram import Chat, Message, Update, User  # noqa: E402

from rawdesc_harness import world  # noqa: E402,F401

SLOW = 0.15          # one renter message costs this long (stands in for the 2-3 s AI read)


def _update(update_id, uid, text):
    user = User(id=uid, first_name="R", is_bot=False, language_code="en")
    chat = Chat(id=uid, type=Chat.PRIVATE)
    msg = Message(message_id=update_id, date=dt.datetime.now(dt.timezone.utc), chat=chat, from_user=user,
                  text=text)
    return Update(update_id=update_id, message=msg)


@pytest.fixture
def renter_app(world, monkeypatch):
    from renter import feat_renter
    seen = []

    async def slow_on_text(update, ctx):
        uid = update.effective_user.id
        seen.append(("start", uid, update.message.text, time.monotonic()))
        await asyncio.sleep(SLOW if uid == 1001 else 0)
        seen.append(("end", uid, update.message.text, time.monotonic()))

    monkeypatch.setattr(feat_renter, "on_text", slow_on_text)
    feat_renter._flood.clear()
    app = feat_renter.build_application("123456:TEST-not-a-real-token")
    # no network: the fetcher and handlers below never call the Bot API; bot.id is known from the token
    app._initialized = True
    app.bot._bot_user = User(id=123456, first_name="RenterBot", is_bot=True, username="renter_test_bot")
    app.bot._initialized = True
    yield app, seen
    feat_renter._flood.clear()


async def _run(app, updates, wait):
    fetcher = asyncio.create_task(app._update_fetcher())
    for upd in updates:
        await app.update_queue.put(upd)
    await asyncio.sleep(wait)
    from telegram.ext._application import _STOP_SIGNAL
    await app.update_queue.put(_STOP_SIGNAL)
    await fetcher
    pending = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    if pending:
        await asyncio.wait(pending, timeout=SLOW * 25)


def test_renter_app_uses_the_per_person_processor(renter_app):
    from core.concurrency import PerUserUpdateProcessor
    app, _ = renter_app
    assert isinstance(app.update_processor, PerUserUpdateProcessor)


def test_other_renter_is_answered_while_one_floods(renter_app):
    app, seen = renter_app
    flood = [_update(i + 1, 1001, f"a{i}") for i in range(20)]
    b = _update(100, 2002, "b")
    asyncio.run(_run(app, flood + [b], wait=SLOW * 22))
    a_ends = [t for kind, uid, _, t in seen if kind == "end" and uid == 1001]
    b_end = [t for kind, uid, _, t in seen if kind == "end" and uid == 2002]
    assert len(a_ends) == 20 and b_end, f"phep thu khong do duoc gi: A {len(a_ends)}/20, B {len(b_end)}"
    first_a = min(t for kind, uid, _, t in seen if kind == "start" and uid == 1001)
    waited = b_end[0] - first_a
    assert waited < SLOW * 2, (f"tin cua B cho {waited:.2f} giay sau khi A bat dau don tin "
                               f"(A xu ly {SLOW} giay/tin, 20 tin)")
    assert b_end[0] < a_ends[2], "B chi duoc tra loi sau khi A da xong vai tin"


def test_one_renters_messages_keep_their_order(renter_app):
    app, seen = renter_app
    flood = [_update(i + 1, 1001, f"a{i}") for i in range(12)]
    asyncio.run(_run(app, flood, wait=SLOW * 14))
    order = [(kind, text) for kind, uid, text, _ in seen if uid == 1001]
    expected = [(k, f"a{i}") for i in range(12) for k in ("start", "end")]
    assert order == expected, f"tin cua cung mot nguoi chay xen nhau/sai thu tu: {order[:8]}"
