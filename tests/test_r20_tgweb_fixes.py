"""SEC-R20 sau lượt thử Telegram Web 20/11: 3 lỗi (báo cáo tgweb-run-secr20-20-11.md)."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "sec_r20"))
sys.path.insert(0, str(HERE / "acceptance" / "sec3b"))
sys.path.insert(0, str(HERE / "acceptance" / "pronoun"))

import db  # noqa: E402
from r20_harness import (H7_3_22, REDIRECT_BESIDE_POST, bot_world, chu, holds, listings, photo, play,  # noqa: E402
                         run, stored_texts)

TAX = "a ơi cho thuê căn này thì đóng thuế bao nhiêu % vậy"
WAIT_FORM = "Tin này đang chờ bổ sung trên form"
POST = "Căn 2PN Monarchy 14tr/th full nt, view sông"

def expire_quiet(h, uid):
    """FIX5 (Khanh 29/11): a loose photo is held quietly; with no post text in 5 minutes the question comes.
    Stands in for the end of that window."""
    from intake import feat_intake
    entry = feat_intake._quiet_photos.get(uid)
    if entry is not None:
        run(feat_intake._quiet_photos_expired(uid, h.ctx(uid), entry))
        run(h.drain())


def _short(replies):
    return [r[:70] for r in replies]


def _wait_form(h, uid):
    rows = listings(uid)
    assert len(rows) == 1
    h.ctx(uid).user_data["awaiting"] = {"listing_id": rows[0]["id"], "field": "web_required_fields",
                                        "remaining": [], "prompt_fields": []}


def test_offtopic_while_draft_waits_on_form_is_redirected(monkeypatch, tmp_path):
    """Lỗi 1: bài nháp chờ form + câu hỏi thuế -> câu Q1, không phải 'chờ bổ sung'; trạng thái chờ giữ nguyên."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9401, "anh")
    run(play(h, uid, [photo(3), chu(POST, 2)], "401"))
    _wait_form(h, uid)
    n = len(h.outbox)
    run(h.text(uid, TAX))
    replies = h.texts_to(uid, n)
    kept = stored_texts(uid)
    awaiting = h.ctx(uid).user_data.get("awaiting")
    h.close()
    assert REDIRECT_BESIDE_POST in replies, _short(replies)
    assert not any(WAIT_FORM in r for r in replies), _short(replies)
    assert not holds(kept, TAX)
    assert awaiting and awaiting["field"] == "web_required_fields", "trạng thái chờ form phải giữ nguyên"


def test_other_text_while_waiting_on_form_unchanged(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9402, "anh")
    run(play(h, uid, [photo(3), chu(POST, 2)], "402"))
    _wait_form(h, uid)
    n = len(h.outbox)
    run(h.text(uid, "ok"))
    replies = h.texts_to(uid, n)
    h.close()
    assert any(WAIT_FORM in r for r in replies), _short(replies)


def test_caption_with_post_and_tax_question_sends_q1_after_card(monkeypatch, tmp_path):
    """Lỗi 2: ảnh có chú thích = bài + câu thuế (H7-3-22) -> có căn VÀ câu Q1 sau thẻ."""
    from pron_harness import FakeUpdate
    from intake import feat_intake
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9403, "anh")

    async def go():
        msg = h._msg(uid, photo_ids=["AgADr20cap1"])
        msg.caption = H7_3_22
        await feat_intake.on_photo(FakeUpdate(message=msg), h.ctx(uid))
        await h.drain()
        h.offset += 30
        await h.settle(uid)
    run(go())
    rows, replies = listings(uid), h.texts_to(uid)
    h.close()
    assert len(rows) == 1, len(rows)
    assert REDIRECT_BESIDE_POST in replies, _short(replies)


# ---- Lỗi 3: ảnh ở nhánh hỏi chọn bài --------------------------------------------------------------------------
P_NOPHOTO_A = "Cho thuê studio Phạm Văn Đồng giá 7tr5, full nt, lh 0905123456"
P_NOPHOTO_B = "Căn 2PN Monarchy 14tr/th full nt, view sông, lh 0905123456"
P_PHOTO = "Căn 1PN Euro Village 8tr, lh 0905123456"
ACK = "Đã nhận ảnh"


def _asks(h, uid, since=0):
    return [m for m in h.to(uid, since) if "muốn ghép" in (m["text"] or "")]


def test_ask_branch_sends_receipt_before_question(monkeypatch, tmp_path):
    """Lỗi 3a: 2 bài chữ chưa ảnh, 3 ảnh lẻ -> có 'Đã nhận ảnh' (trước câu hỏi), và đúng 1 câu hỏi."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9404, "anh")
    run(play(h, uid, [chu(P_NOPHOTO_A), chu(P_NOPHOTO_B, 40)], "404"))
    # ảnh lẻ cách nhau 1 giây, không settle (đang trong cửa sổ)
    n = len(h.outbox)
    for i in range(3):
        h.offset += 1
        run(h.photo(uid, f"AgADr20ask{i}"))
    expire_quiet(h, uid)
    texts = h.texts_to(uid, n)
    h.close()
    ask_idx = [i for i, t in enumerate(texts) if "muốn ghép" in t]
    ack_idx = [i for i, t in enumerate(texts) if ACK in t]
    assert len(ask_idx) == 1, [t[:60] for t in texts]
    assert len(ack_idx) == 1 and ack_idx[0] < ask_idx[0], [t[:60] for t in texts]


def test_ask_candidates_summary_card_and_kept_post_one_grouped_question(monkeypatch, tmp_path):
    """Ca 6b, đổi theo Khanh 20/11 (sau SEC-R20, popup "Hỏi A hay B"): thẻ tóm tắt căn A (đã có ảnh) đang chờ + 1 bài
    chữ B chưa ảnh, 3 ảnh lẻ cách 1 giây -> HỎI A hay B (luật 31/10 + 5/11, như đường album), không ghép thẳng vào B.
    "Bài đã có ảnh không tính" chỉ áp khi đếm >=2 bài chữ đang giữ ngoài thẻ tóm tắt (Q10). Q11 giữ: đúng 1 câu hỏi
    cho cả 3 ảnh, 1 lần bấm đưa cả 3 ảnh vào bài chọn."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9405, "anh")
    run(play(h, uid, [photo(2), chu(P_PHOTO, 2)], "405a"))     # bài có ảnh (thành căn, thẻ tóm tắt chờ)
    run(play(h, uid, [chu(P_NOPHOTO_B, 40)], "405b"))          # bài chữ chưa ảnh
    # PHOTOLATEST (Khanh 01/12): within 10 min the photos go to the latest post at once; 601 s keeps the question case.
    h.offset += 601
    n = len(h.outbox)
    for i in range(3):
        h.offset += 1
        run(h.photo(uid, f"AgADr20b{i}"))
    expire_quiet(h, uid)   # FIX5b: with the summary card open the question also waits 5 minutes
    asks = _asks(h, uid, n)
    assert len(asks) == 1, [m["text"][:60] for m in h.to(uid, n)]
    buttons = [b.callback_data for r in getattr(asks[0].get("markup"), "inline_keyboard", []) for b in r]
    assert [d for d in buttons if d.startswith("paste:cur:")], buttons      # căn A trên thẻ vẫn là một lựa chọn
    pick = [d for d in buttons if d.startswith("paste:pick:")]
    assert len(pick) == 1, buttons
    run(h.tap(uid, pick[0]))
    run(h.settle(uid))
    h.offset += 30
    run(h.settle(uid))
    rows = listings(uid)
    h.close()
    owner = [r for r in rows if r["parsed"].get("price_vnd") == 14_000_000]
    assert owner, [r["parsed"].get("price_vnd") for r in rows]
    assert len(owner[0].get("photo_file_ids") or db.get_listing(owner[0]["id"]).get("photo_file_ids") or []) == 3


def test_ask_two_candidates_one_grouped_question_one_tap_for_all(monkeypatch, tmp_path):
    """Q10/Q11: 2 bài chưa ảnh + 1 bài đã có ảnh, 3 ảnh lẻ -> 1 câu hỏi 2 nút (không có bài đã ảnh), 1 lần bấm cho 3 ảnh."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9406, "anh")
    edits = []

    async def _edit(*a, **k):
        edits.append(k.get("text") or a)
    h.ctx(uid).bot.edit_message_text = _edit
    run(play(h, uid, [photo(2), chu(P_PHOTO, 2)], "406a"))
    run(play(h, uid, [chu(P_NOPHOTO_A), chu(P_NOPHOTO_B, 40)], "406b"))
    # PHOTOLATEST (Khanh 01/12): within 10 min the photos go to the latest post at once; 601 s keeps the question case.
    h.offset += 601
    n = len(h.outbox)
    for i in range(3):
        h.offset += 1
        run(h.photo(uid, f"AgADr20c{i}"))
    expire_quiet(h, uid)   # FIX5b: with the summary card open the question also waits 5 minutes
    asks = _asks(h, uid, n)
    assert len(asks) == 1, [m["text"][:60] for m in h.to(uid, n)]
    buttons = [b.callback_data for r in getattr(asks[0].get("markup"), "inline_keyboard", []) for b in r]
    pick = [d for d in buttons if d.startswith("paste:pick:")]
    assert len(pick) == 2, buttons
    run(h.tap(uid, pick[0]))
    rows = listings(uid)
    h.close()
    mon = [r for r in rows if r["parsed"].get("price_vnd") == 14_000_000]
    assert mon, [r["parsed"].get("price_vnd") for r in rows]
    from db import core
    assert len(mon[0].get("photo_file_ids") or db.get_listing(mon[0]["id"]).get("photo_file_ids") or []) == 3
