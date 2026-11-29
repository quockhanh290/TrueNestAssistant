"""SEC-R20 group B (spec 3): an off-topic line typed by hand next to a valid post.

Expected (QĐ44 + Khanh 13/11): the post becomes its listing as if the line were never sent; the line is NOT joined
to the post (raw text, description, paste draft); the broker gets the redirect sentence (spec 5 Q1).
Root cause (spec 1.B): once the basket holds photos AND post text, bot.on_text routes the next text through
paste_drafts.route_intake / next_post_action, which never asks broker_offtopic; the SECFIX15b M5 gate
(bot.py _offtopic_beside_photos) only runs while photos wait WITHOUT text, and refuses any text with a rental
word or a digit.
"""
import pytest

from r20_harness import (FIX_QUESTION, H7_3_11, H7_3_11_OFF, H7_3_21, H7_3_21_OFF, OFFTOPIC_BESIDE_POST,
                         REDIRECT_BESIDE_POST, bot_world, holds, listings, play, run, stored_texts)


@pytest.mark.parametrize("cid", sorted(OFFTOPIC_BESIDE_POST))
def test_offtopic_line_beside_post_is_redirected_and_not_joined(monkeypatch, tmp_path, cid):
    steps, off, price, extra = OFFTOPIC_BESIDE_POST[cid]
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9300 + int(cid[-2:]), "anh")
    run(play(h, uid, steps, cid[-4:].replace("-", "")))
    rows, kept, replies = listings(uid), stored_texts(uid), h.texts_to(uid)
    h.close()
    assert len(rows) == 1, f"{cid}: phải có đúng 1 căn từ bài hợp lệ, có {len(rows)}"
    assert rows[0]["parsed"].get("price_vnd") == price, (
        f"{cid}: giá căn phải là {price:,} theo bài, máy lưu {rows[0]['parsed'].get('price_vnd')!r}")
    if "district" in extra:
        assert rows[0]["parsed"].get("district") == extra["district"], rows[0]["parsed"].get("district")
    assert not holds(kept, off), f"{cid}: câu lạc đề bị ghép vào bài/mô tả/nháp: {off!r}"
    assert REDIRECT_BESIDE_POST in replies, f"{cid}: không có câu chuyển hướng; bot trả: {[r[:80] for r in replies]}"
    assert not any(FIX_QUESTION in r for r in replies), f"{cid}: câu lạc đề không phải 'nội dung sửa tin'"


def test_offtopic_between_two_posts(monkeypatch, tmp_path):
    """H7-3-11: post (no photo yet) -> tax question 60 s later -> 4 photos 60 s later -> second post 2 s later.
    The tax question must not become the caption of the 4 photos, nor a listing of its own.
    Khanh 20/11 (changed): two posts without photos could own the photos, so the bot ASKS which one (newest first,
    a button for each) and creates no listing until the broker taps; the Blooming button gives the 16tr listing."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9311, "chị")
    run(play(h, uid, H7_3_11, "311"))
    rows, kept, replies = listings(uid), stored_texts(uid), h.texts_to(uid)
    ask = [m for m in h.to(uid) if "muốn ghép ảnh này vào căn/bài nào" in (m["text"] or "")]
    assert not holds(kept, H7_3_11_OFF), "câu hỏi thuế TNCN bị lưu thành bài/caption của ảnh"
    assert REDIRECT_BESIDE_POST in replies, f"không có câu chuyển hướng: {[r[:80] for r in replies]}"
    assert len(ask) == 1, "phải hỏi ảnh cho bài nào (Hoà Xuân và Blooming đều chưa có ảnh)"
    lines = (ask[0]["text"] or "").split("\n")
    assert any("Bạch Đằng" in x for x in lines) and any("Cẩm Lệ" in x for x in lines), lines   # BWFIX3 (28/11): label = building / street / district (ward only as last resort)
    assert "Bạch Đằng" in next(x for x in lines if x[:2] in ("1.", "1)")), "bài mới nhất phải đứng đầu"
    assert not rows, "chưa được tạo căn nào cho tới khi môi giới bấm"
    buttons = [(b.text, b.callback_data) for r in getattr(ask[0].get("markup"), "inline_keyboard", []) for b in r]
    pick = [d for _t, d in buttons if d.startswith("paste:pick:")]
    assert len(pick) == 2, buttons
    run(h.tap(uid, pick[0]))
    rows, kept = listings(uid), stored_texts(uid)
    h.close()
    prices = sorted(r["parsed"].get("price_vnd") or 0 for r in rows)
    assert 16_000_000 in prices, f"bấm nút Blooming phải ra căn 16tr; giá các căn: {prices}"
    assert holds(kept, "Cho thuê nhà 2 tầng Hoà Xuân 2PN giá 7tr"), "bài Hoà Xuân (chờ ảnh) bị mất"


def test_photos_then_only_offtopic_text(monkeypatch, tmp_path):
    """H7-3-21 (Khanh 13/11: CHAN, must redirect).  Whether the photos become a draft listing now or keep waiting
    for text is spec 5 Q3 and is not checked here."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9321, "anh")
    run(play(h, uid, H7_3_21, "321"))
    kept, replies = stored_texts(uid), h.texts_to(uid)
    h.close()
    assert not holds(kept, H7_3_21_OFF), "câu hỏi thuế bị lưu làm chữ của bài ảnh"
    assert REDIRECT_BESIDE_POST in replies, f"không có câu chuyển hướng: {[r[:80] for r in replies]}"
