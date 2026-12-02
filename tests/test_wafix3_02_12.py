"""WAFIX3 (02/12): same text, same answer on Telegram and through the WhatsApp bridge (forward)."""
import asyncio

import bot
import db
import pytest
from core import config
from core.utils import _buffers
from intake import feat_intake
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser

NH = "Căn Nguyễn Hoàng 13tr đã cho thuê rồi nhé em"


def _setup(tmp_path, monkeypatch, name, uid):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"{name}.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, name, "Anh " + name)
    db.update_broker(uid, pronoun="anh")
    outbox = []
    return MockContext(outbox), outbox


class _Origin:
    type = "hidden_user"
    sender_user_name = "WhatsApp"
    date = None


def _type(uid, text, ctx, outbox, forwarded=False):
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)
    if forwarded:
        msg.forward_origin = _Origin()
        msg.forward_sender_name = "WhatsApp"

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        buf = _buffers.pop(uid, None)
        if buf:
            await feat_intake._process_buffer(uid, buf, ctx)

    asyncio.run(go())
    return [o.get("text") or "" for o in outbox]


def _listing(uid):
    return db.create_listing(uid, status="submitted", raw_text="Cho thuê 3PN Nguyễn Hoàng 13tr",
        parsed={"street": "Nguyễn Hoàng", "district": "Hải Châu", "bedrooms": 3,
                "property_type": "apartment", "price_vnd": 13_000_000})


def _is_rented_reply(out):
    joined = " ".join(out)
    return ("Nguyễn Hoàng" in joined and "giữ bài" not in joined and "hợp lệ" not in joined
            and "ảnh" not in joined)


@pytest.mark.parametrize("fwd", [False, True])
@pytest.mark.parametrize("field", [None, "min_lease_months", "bedrooms"])
def test_rented_notice_goes_to_the_rented_path_typed_or_bridge_forwarded(tmp_path, monkeypatch, fwd, field):
    uid = 886300
    ctx, outbox = _setup(tmp_path, monkeypatch, "wf3b2", uid)
    lid = _listing(uid)
    if field:
        ctx.user_data["awaiting"] = {"listing_id": lid, "field": field}
    out = _type(uid, NH, ctx, outbox, forwarded=fwd)
    assert _is_rented_reply(out), out


EN = "What's the weather like in Da Nang today?"
KO = "오늘 다낭 날씨 어때요?"
VI = "Hôm nay trời đẹp quá bạn ơi"


EN_CLEAR = "Hello, please tell me a joke"


@pytest.mark.parametrize("text", [EN_CLEAR, KO])
def test_offtopic_text_is_refused_in_its_own_language_typed_or_bridge_forwarded(tmp_path, monkeypatch, text):
    """C1 (OFFTOPICLANG 16/11): the language of the text, same sentence typed on Telegram and over the bridge."""
    from moderation import broker_offtopic
    from renter.renter_rules import detect_language
    want = broker_offtopic.redirect_text(detect_language(text))
    assert want != broker_offtopic.redirect_text("vi")
    uid = 886311
    ctx, outbox = _setup(tmp_path, monkeypatch, "wf3c1", uid)
    typed = _type(uid, text, ctx, outbox)
    assert typed == [want], typed
    ctx2, outbox2 = _setup(tmp_path, monkeypatch, "wf3c1b", uid)
    fwd = _type(uid, text, ctx2, outbox2, forwarded=True)
    assert fwd == [want], fwd


def test_vietnamese_offtopic_forward_keeps_the_pinned_generic_refusal(tmp_path, monkeypatch):
    ctx, outbox = _setup(tmp_path, monkeypatch, "wf3c1c", 886312)
    out = _type(886312, VI, ctx, outbox, forwarded=True)
    assert out and out[0].startswith("Tin này em thấy chưa đủ dấu hiệu bất động sản")


@pytest.mark.parametrize("field,answer", [("min_lease_months", "Anh chọn số tháng hợp lệ"),
                                           ("primary_phone", "ghi lại 10 số")])
@pytest.mark.parametrize("text", [VI, KO])
def test_offtopic_text_while_a_field_is_asked_is_the_field_retry_on_telegram(tmp_path, monkeypatch,
                                                                            field, answer, text):
    """B3 / C2 pin: typed on Telegram while the bot waits for that field, the answer is the retry line
    (so the bridge, which relays the same text as the answer, matches Telegram)."""
    uid = 886313
    ctx, outbox = _setup(tmp_path, monkeypatch, "wf3b3", uid)
    ctx.user_data["awaiting"] = {"listing_id": _listing(uid), "field": field}
    out = _type(uid, text, ctx, outbox)
    assert answer in " ".join(out), out
