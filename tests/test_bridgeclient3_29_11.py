"""BRIDGECLIENT2 items 2-5 (Khanh 29/11): every client question on the Zalo / WhatsApp bridge is
answered by a number or carries a link that opens the right mini-app screen.

(2) "Đã lưu khách" on the bridge: the go-on choice reads "Sửa sau, tìm luôn" and a line links the
    client's edit screen (startapp ce_<hex> -> /clients/cli:<hex>/edit); the card's old note
    "Chỗ nào chưa đúng thì lưu trước rồi sửa trong TrueNest…" is gone.
(3) "Cập nhật hàng" after match results: "1️⃣ Cập nhật ngay" answers with the Quản lý căn link,
    "2️⃣ Để sau" taps enrich:later.
(4) "Em chưa ghép câu này…": "1️⃣ Đúng, là nội dung sửa" (paste:fix) / "2️⃣ Không phải" (paste:nofix).
(5) match results of a saved client carry the "Căn phù hợp với khách" link (cm_<hex>).
"""
import json
import shutil
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_bridgeclient_28_11 import UID, _STORY, _row, _run, broker_path  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
BOT = "truenest_test_bot"          # test_bridgeclient_28_11._run patches core.config.BOT_USERNAME
OLD_NOTE = "Chỗ nào chưa đúng thì lưu trước rồi sửa trong TrueNest"


def _cid(path):
    with closing(sqlite3.connect(path)) as c:
        rows = [r[0] for r in c.execute("SELECT id FROM clients WHERE broker_id = ?", (UID,))]
    assert len(rows) == 1, rows
    return rows[0]


# ------------------------------------------------------------------ router (real JS in node)
def _router(codes):
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    src = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    start = src.index("function fromStartParam(p)")
    end = src.index("\n  }\n", start) + 4
    js = src[start:end] + "\nconsole.log(JSON.stringify(" + json.dumps(codes) + ".map(fromStartParam)));"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_router_opens_client_edit_and_matches():
    assert _router(["ce_0123456789ab", "cm_0123456789ab", "ce_0123", "cx_0123456789ab",
                    "c_0123456789ab"]) == [
        "/clients/cli:0123456789ab/edit", "/clients/cli:0123456789ab/matches", "", "",
        "/clients/cli:0123456789ab"]


# ------------------------------------------------------------------ (2) + (5) real bot, both bridges
_SAVED_STORY = _STORY + [
    {"answer": {"text": "1", "quote": "last_options", "src_ref": "R5"}},   # 1. Sửa sau, tìm luôn
    {"quiet": 2.0}, {"mark_sent": 1},
]


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
def test_saved_client_has_edit_later_and_edit_link(broker_path, channel):  # noqa: F811
    res = _run(broker_path, _SAVED_STORY, channel=channel)
    hexid = _cid(broker_path)[len("cli:"):]
    for card in [r for r in res["relay"] if "Em bóc được như này" in (r.get("text") or "")]:
        assert OLD_NOTE not in card["text"]
    saved = _row(res, "Đã lưu khách")
    assert saved["channel"] == channel
    # intake/bridge_relay._BRIDGE_PREFIX_LABELS
    assert [o["label"] for o in saved["options"]] == ["Sửa sau, tìm luôn"]
    link = f"✏️ Sửa thông tin khách ngay: https://t.me/{BOT}?startapp=ce_{hexid}"
    assert link in saved["text"].splitlines()
    assert saved["text"].index(link) < saved["text"].index("Gõ số để chọn")
    # (5) the match step that follows names the client's "Căn hợp với khách" screen
    after = [r for r in res["relay"] if r["id"] > saved["id"]]
    assert any(f"🏠 Căn phù hợp với khách: https://t.me/{BOT}?startapp=cm_{hexid}"
               in (r.get("text") or "").splitlines() for r in after), \
        [(r.get("text") or "")[:80] for r in after]
    for r in res["relay"]:
        assert r["channel"] == channel


# ------------------------------------------------------------------ relay unit (real relay_content)
def _kb(*buttons):
    return {"inline_keyboard": [[b] for b in buttons]}


def test_links_and_labels_from_match_results(monkeypatch):
    from core import config
    from intake import bridge_relay
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)
    cid = "cli:00aa11bb22cc"
    data = {"text": "Em tìm được 1 tin phù hợp", "reply_markup": _kb(
        {"text": "1. Gửi cho khách", "callback_data": f"client:send:{cid}:tg:abcabcabcabc"},
        {"text": "📣 Đăng tìm liên môi giới", "callback_data": f"client:xpost:{cid}"},
        {"text": "✅ Cập nhật ngay", "callback_data": "enrich:start"},
        {"text": "⏭️ Để sau", "callback_data": "enrich:later"})}
    text, options = bridge_relay.relay_content(data)
    assert [(o["label"], o["data"]) for o in options] == [
        ("Cập nhật ngay", "enrich:start"), ("Để sau", "enrich:later")]
    links = bridge_relay.relay_links(data)
    assert links == [f"🏠 Căn phù hợp với khách: https://t.me/{BOT}?startapp=cm_00aa11bb22cc"]
    out, styles = bridge_relay.build_bridge_text(text, options, links=links)
    assert out.splitlines() == ["Em tìm được 1 tin phù hợp", "", links[0], "Gõ số để chọn:",
                                "1️⃣ Cập nhật ngay", "2️⃣ Để sau"]
    # the URL line is never wrapped in bold (WhatsApp "*" would break the link)
    start = len("Em tìm được 1 tin phù hợp\n\n".encode("utf-16-le")) // 2
    assert not [s for s in styles if s[0] >= start and s[0] < start + len(links[0])]
    assert bridge_relay.relay_links({"text": "x", "reply_markup": _kb(
        {"text": "1", "callback_data": f"client:send:{cid}:tg:1"},
        {"text": "2", "callback_data": "client:send:cli:999999999999:tg:1"})}) == []


def test_fix_ask_is_numbered_only_beside_not_a_fix():
    from intake import bridge_relay
    ask = {"text": "Em chưa ghép câu này vào tin.", "reply_markup": {"inline_keyboard": [[
        {"text": "Đây là nội dung sửa tin", "callback_data": "paste:fix:ab12"},
        {"text": "Không phải", "callback_data": "paste:nofix:ab12"}]]}}
    _, options = bridge_relay.relay_content(ask)
    assert [(o["label"], o["data"]) for o in options] == [
        ("Đúng, là nội dung sửa", "paste:fix:ab12"), ("Không phải", "paste:nofix:ab12")]
    renter = {"text": "Tin này có vẻ là nhu cầu tìm nhà.", "reply_markup": {"inline_keyboard": [[
        {"text": "Thêm khách", "callback_data": "clients:frompost:aa"},
        {"text": "Đây là nội dung sửa tin", "callback_data": "paste:fix:ab12"}]]}}
    _, options = bridge_relay.relay_content(renter)
    assert [o["data"] for o in options] == ["clients:frompost:aa"]   # F1 unchanged


# ------------------------------------------------------------------ (4) the real Telegram handlers
def _q(data, uid=UID):
    sent = {}

    async def edit(text, **kw):
        sent.update(text=text, **kw)

    async def answer(*a, **k):
        return None
    return SimpleNamespace(data=data, answer=answer, edit_message_text=edit,
                           from_user=SimpleNamespace(id=uid),
                           message=SimpleNamespace(chat_id=uid)), sent


def test_fix_question_sends_both_choices_and_not_a_fix_closes_it(broker_path):  # noqa: F811
    import asyncio
    from intake import feat_intake
    calls = []

    async def send_message(chat_id, text, **kw):
        calls.append((chat_id, text, kw))
    ctx = SimpleNamespace(user_data={}, bot=SimpleNamespace(send_message=send_message))
    update = SimpleNamespace(message=SimpleNamespace(chat=SimpleNamespace(id=UID), message_id=5,
                                                     reply_to_message=None))
    assert asyncio.run(feat_intake.send_intake_fix_question(
        update, ctx, UID, "đổi giá 9tr", confirming={"listing_id": "tg:abcabcabcabc"}))
    chat, text, kw = calls[-1]
    assert chat == UID and text.startswith("Em chưa ghép câu này vào tin.")
    row = kw["reply_markup"].inline_keyboard[0]
    token = next(iter(ctx.user_data["renter_fixes"]))
    assert [(b.text, b.callback_data) for b in row] == [
        ("Đây là nội dung sửa tin", f"paste:fix:{token}"), ("Không phải", f"paste:nofix:{token}")]
    q, sent = _q(f"paste:nofix:{token}")
    asyncio.run(feat_intake.kept_paste_callback(SimpleNamespace(callback_query=q), ctx))
    assert sent["text"] == feat_intake.NOT_A_FIX_TEXT == "Dạ, em không ghép câu đó vào tin nhé."
    assert ctx.user_data["renter_fixes"] == {}
    q2, sent2 = _q(f"paste:nofix:{token}")       # tap twice / old message
    asyncio.run(feat_intake.kept_paste_callback(SimpleNamespace(callback_query=q2), ctx))
    assert sent2["text"] == "Bài này đã hết hạn hoặc đã được xử lý."


# ------------------------------------------------------------------ (3) answer_to_bot
def test_update_now_answers_with_listing_link(broker_path, monkeypatch):  # noqa: F811
    import bridge_save
    from core import config
    from db import bridge as B
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)
    B.open_session(UID, "zalo")
    opts = [{"n": 1, "label": "Cập nhật ngay", "data": "enrich:start"},
            {"n": 2, "label": "Để sau", "data": "enrich:later"}]
    B.add_relay(UID, "zalo", "Anh có muốn cập nhật hàng của mình luôn không?", opts, 31)
    out = bridge_save.answer_to_bot(UID, "1", "zalo")
    assert out == {"ok": True, "kind": "link"}
    last = B.latest_relay(UID, "zalo")
    # bridge_save.enrich_link_text
    assert last["text"] == f"Anh mở Quản lý căn để cập nhật thông tin căn: https://t.me/{BOT}?startapp=l"
    assert B.open_relays(UID, "zalo") == []          # the question is answered
    with closing(sqlite3.connect(broker_path)) as c:
        queued = [json.loads(r[0]) for r in c.execute(
            "SELECT payload FROM outbox_notifications WHERE ntype = 'bridge_answer'")]
    assert queued == []                               # no Telegram enrich:start toggle flow
