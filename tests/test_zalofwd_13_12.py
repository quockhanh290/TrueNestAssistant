"""ZALOFWD 13/12/2026: thẻ xác nhận căn chuyển tiếp (Zalo / WhatsApp qua cầu, hoặc chuyển tiếp
Telegram từ kênh) có dòng «↗️ (chuyển tiếp từ …)». Môi giới sửa trên thẻ thì thẻ vẽ lại phải GIỮ dòng này.

Gốc lỗi (đọc code 13/12):
- feat_intake._card_notes đọc cứng khoá «confirming»; thẻ Zalo/WA nằm ở «confirming:<kênh>».
- feat_listings._finish_edit / edit_cancel_cb gọi _confirm_summary không truyền forward_source.
- feat_intake «cfm:dropno» vẽ lại thiếu nguồn.
"""
import asyncio
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "e2efix3"))
from e3_harness import (LONG_POST, OWNER, FakeChat, FakeMessage, FakeQuery,  # noqa: E402
                        FakeUpdate, FakeUser, Harness)

import db  # noqa: E402
from core import confirm_channel as _cc  # noqa: E402
from core import utils  # noqa: E402
from intake import feat_intake  # noqa: E402

CASES = [("telegram", "Kênh Cho Thuê Đà Nẵng"), ("zalo", "Zalo"), ("whatsapp", "WhatsApp")]
IDS = [c[0] for c in CASES]


@pytest.fixture
def h(monkeypatch, tmp_path):
    x = Harness(monkeypatch, tmp_path)
    x.ctx(OWNER).user_data = _cc.ChannelUserData()     # as bot.main installs it
    yield x
    x.close()


_UPD = [910000]


def _run(h, uid, handler, upd):
    """The way the Application runs an update: channel scope (group -4) first."""
    cursor = len(h.outbox)

    async def go():
        await _cc.scope_update(upd, h.ctx(uid))
        await handler(upd, h.ctx(uid))
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def _typed(h, uid, text, channel):
    """A typed message; the bridge tags its update with the channel (feat_bridge)."""
    import bot
    upd = FakeUpdate(message=FakeMessage(h, FakeChat(uid), FakeUser(uid), text=text))
    _UPD[0] += 1
    upd.update_id = _UPD[0]
    if channel != "telegram":
        _cc.note_update(upd.update_id, channel)
    return _run(h, uid, bot.on_text, upd)


def _tap(h, uid, data, channel):
    """A button; a tap that came through the bridge has id «bridge:<kênh>:…»."""
    import bot
    q = FakeQuery(h, data, FakeUser(uid), FakeMessage(h, FakeChat(uid), FakeUser(uid)))
    if channel != "telegram":
        q.id = f"bridge:{channel}:1"
    upd = FakeUpdate(callback_query=q)
    upd.update_id = None
    return _run(h, uid, bot.on_callback, upd)


def _open_price_edit(h, lid, channel):
    _tap(h, OWNER, f"editfield:{lid}:price_vnd:0:s:a", channel)
    editing = h.ctx(OWNER).user_data.get(_cc.scoped_key("editing", channel)) or {}
    assert editing.get("field") == "price_vnd", ("setup: bước sửa giá chưa mở", channel, editing)


def _fwd_card(h, channel, source):
    h.text(OWNER, LONG_POST)
    buf = utils._buffers.get(OWNER)
    if buf is not None:
        buf["photos"] = ["AgACphotoP1"]

        async def go():
            await feat_intake._detach_and_flush_buffer(OWNER, buf, h.ctx(OWNER))
            await h._drain()
        asyncio.run(go())
    ud = h.ctx(OWNER).user_data
    conf = ud.pop("confirming", None) or {}
    lid = conf.get("listing_id")
    assert lid, "setup: thẻ chờ lưu chưa mở"
    conf["forward_source"] = source
    ud[_cc.card_key(channel)] = conf
    return lid


def _line(source):
    return f"↗️ (chuyển tiếp từ {source})"


def _cards(out):
    return [e.get("text") or "" for e in out if "Em tóm tắt lại tin này nhé" in (e.get("text") or "")]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("channel,source", CASES, ids=IDS)
def test_typed_change_keeps_forward_line(h, channel, source):
    lid = _fwd_card(h, channel, source)
    out = _typed(h, OWNER, "giá 13tr", channel)
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 13_000_000
    cards = _cards(out)
    assert cards and _line(source) in cards[-1], [e.get("text") for e in out]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("channel,source", CASES, ids=IDS)
def test_edit_button_keeps_forward_line(h, channel, source):
    lid = _fwd_card(h, channel, source)
    _open_price_edit(h, lid, channel)
    out = _typed(h, OWNER, "13tr", channel)
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 13_000_000
    cards = _cards(out)
    assert cards and _line(source) in cards[-1], [e.get("text") for e in out]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("channel,source", CASES, ids=IDS)
def test_edit_cancel_keeps_forward_line(h, channel, source):
    lid = _fwd_card(h, channel, source)
    _open_price_edit(h, lid, channel)
    # Gọi thẳng edit_cancel_cb (sau scope_update), KHÔNG qua bot.on_callback: bộ định tuyến
    # coi «editcancel:» là nút rời bước (bot._LEAVE_STEP_PREFIXES) nên release_pending_steps
    # xoá thẻ xác nhận của kênh TRƯỚC khi edit_cancel_cb chạy -> nhánh «quay về thẻ» không
    # bao giờ tới được qua router (lỗi riêng, đã báo điều phối 13/12, không sửa ở ZALOFWD).
    from listings import feat_listings
    q = FakeQuery(h, f"editcancel:{lid}:0:a", FakeUser(OWNER),
                  FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER)))
    if channel != "telegram":
        q.id = f"bridge:{channel}:1"
    upd = FakeUpdate(callback_query=q)
    upd.update_id = None
    out = _run(h, OWNER, feat_listings.edit_cancel_cb, upd)
    cards = _cards(out)
    assert cards and _line(source) in cards[-1], [e.get("text") for e in out]


@pytest.mark.timeout(120)
@pytest.mark.parametrize("channel,source", CASES, ids=IDS)
def test_keep_draft_keeps_forward_line(h, channel, source):
    lid = _fwd_card(h, channel, source)
    out = _tap(h, OWNER, f"cfm:dropno:{lid}", channel)
    cards = _cards(out)
    assert cards and _line(source) in cards[-1], [e.get("text") for e in out]


@pytest.mark.parametrize("channel,source", CASES, ids=IDS)
def test_card_notes_finds_the_channel_card(channel, source):
    class Ctx:
        user_data = {_cc.card_key(channel): {"listing_id": "tg:aaaaaaaaaaaa", "phone_note": "x",
                                              "forward_source": source}}
    assert feat_intake._card_notes(Ctx, "tg:aaaaaaaaaaaa") == ("x", source)
    assert feat_intake._card_notes(Ctx, "tg:bbbbbbbbbbbb") == ("", "")
