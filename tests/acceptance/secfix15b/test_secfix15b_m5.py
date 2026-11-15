"""SECFIX15b M5 (REPORT.md 15/11; Khanh duyet 15/11): chu lac de go tay SAU KHI gui anh khong gop vao bai.

Truoc ban sua: chi co anh dang cho thi moi chu go sau deu gop vao bai (paste_drafts.next_post_action -> "join";
anh da luu lau -> complete_photo_first_text), bot im lang, chu lac de thanh nguon mo ta.
Quyet dinh: bo luat (khong AI, broker_offtopic.is_offtopic) chac chan lac de -> khong gop, tra cau lac de co dinh
dang dung, anh van cho; tinh lac de nhu tin thuong (lap moi phat, quyet dinh 10/11).
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
for sub in ("sec3b", "pronoun"):
    sys.path.insert(0, str(HERE.parent / sub))

from sec3b_harness import REDIRECT_VI, bot_world, events  # noqa: E402
from pron_harness import run  # noqa: E402

OFF = "Cho em hỏi thủ tục tạm trú thế nào?"              # ca minh hoa trong REPORT.md (khong phai bo giu rieng)
OFF2 = "thời tiết hôm nay thế nào"
ON = "Cho thuê căn hộ 2PN Sơn Trà, full nội thất, giá 12 triệu/tháng"


def _texts(h, uid, since):
    return [m["text"] for m in h.to(uid, since)]


def test_offtopic_text_after_photos_is_not_joined_and_gets_the_redirect(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7901, "anh")

    async def go():
        import bot
        await h.photo(uid, "AgADm5photo1")
        assert uid in bot._buffers, "phep thu khong do duoc gi: anh khong mo gio gom"
        since = len(h.outbox)
        await h.text(uid, OFF)
        assert REDIRECT_VI in _texts(h, uid, since), _texts(h, uid, since)
        buf = bot._buffers.get(uid)
        assert buf is not None and buf.get("photos"), "anh phai van cho"
        assert OFF not in (buf.get("texts") or []), "chu lac de bi gop vao bai"
        assert events(uid, "offtopic") == 1, "tinh lac de nhu tin thuong"
    run(go())
    h.close()


def test_offtopic_text_after_saved_photos_is_not_attached(monkeypatch, tmp_path):
    """Anh da gom xong (luu cho chu, duong photo_first): chu lac de go sau cung khong gan vao."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7902, "anh")

    async def go():
        import db
        await h.photo(uid, "AgADm5photo2")
        await h.settle(uid)
        before = db.photo_first_text_route(uid).get("kind")
        assert before in ("attach", "ask"), f"phep thu khong do duoc gi: anh khong cho chu ({before})"
        since = len(h.outbox)
        await h.text(uid, OFF2)
        assert REDIRECT_VI in _texts(h, uid, since), _texts(h, uid, since)
        assert db.photo_first_text_route(uid).get("kind") == before, "anh phai van cho chu"
    run(go())
    h.close()


def test_listing_text_after_photos_still_joins(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7903, "anh")

    async def go():
        import bot
        await h.photo(uid, "AgADm5photo3")
        since = len(h.outbox)
        await h.text(uid, ON)
        assert REDIRECT_VI not in _texts(h, uid, since)
        assert ON in (bot._buffers.get(uid) or {}).get("texts", []), "tin cho thue phai gop vao bai"
    run(go())
    h.close()
