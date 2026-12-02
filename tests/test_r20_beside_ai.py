"""SEC-R20 Q4 / Q5 (Khanh 20/11), written by the coder: the AI pass for a line the rules cannot place, and no strike
for an off-topic line typed next to a valid post.  The model answer is FAKED (ai.offtopic_ai.classify), no network."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "sec_r20"))

from r20_harness import MONARCHY, REDIRECT_BESIDE_POST, bot_world, chu, holds, listings, photo, play, run, stored_texts  # noqa: E402
from sec3b_harness import events  # noqa: E402

def expire_quiet(h, uid):
    """FIX5 (Khanh 29/11): a loose photo is held quietly; with no post text in 5 minutes the question comes.
    Stands in for the end of that window."""
    from intake import feat_intake
    entry = feat_intake._quiet_photos.get(uid)
    if entry is not None:
        run(feat_intake._quiet_photos_expired(uid, h.ctx(uid), entry))
        run(h.drain())


UNSURE = "mọi người ơi hôm nay vui ghê nha"          # no rule places it: not a home line, not chit-chat by pattern


def _go(monkeypatch, tmp_path, uid, answer):
    from ai import offtopic_ai
    calls = []

    def fake(text, **_kw):
        calls.append(text)
        return answer
    monkeypatch.setattr(offtopic_ai, "classify", fake)
    h = bot_world(monkeypatch, tmp_path)
    broker = h.broker(uid, "anh")
    run(play(h, broker, [photo(6), chu(MONARCHY, 2), chu(UNSURE, 3)], str(uid)))
    out = (listings(broker), stored_texts(broker), h.texts_to(broker), events(broker, "offtopic"))
    h.close()
    return out, calls


def test_unsure_line_asks_the_ai_and_off_topic_answer_redirects(monkeypatch, tmp_path):
    (rows, kept, replies, strikes), calls = _go(monkeypatch, tmp_path, 9501, True)
    assert calls == [UNSURE]
    assert REDIRECT_BESIDE_POST in replies and not holds(kept, UNSURE)
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == 14_000_000
    assert strikes == 0, "Q5: an off-topic line beside a real post is not a strike"


def test_unsure_line_with_no_ai_answer_joins_as_before(monkeypatch, tmp_path):
    (rows, kept, replies, strikes), calls = _go(monkeypatch, tmp_path, 9502, None)
    assert calls == [UNSURE]
    assert REDIRECT_BESIDE_POST not in replies and holds(kept, UNSURE)


def test_rules_sure_lines_never_cost_an_ai_call(monkeypatch, tmp_path):
    from ai import offtopic_ai
    calls = []
    monkeypatch.setattr(offtopic_ai, "classify", lambda text, **_kw: calls.append(text))
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9503, "anh")
    run(play(h, uid, [photo(6), chu(MONARCHY, 2), chu("a ơi cho thuê căn này thì đóng thuế bao nhiêu % vậy", 3),
                      chu("Chủ cho nuôi mèo nhỏ nha", 4), chu("ok", 5)], "r503"))
    h.close()
    assert calls == []


# ---- Q2 on the photo-first path, and the late-photo window (H7-3-11, Khanh 20/11) --------------------------------
from r20_harness import H7_3_22  # noqa: E402


def test_photo_first_then_post_with_tax_question_makes_listing_then_q1_after_card(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9531, "anh")
    run(play(h, uid, [photo(6), chu(H7_3_22, 60)], "531"))
    rows, replies = listings(uid), h.texts_to(uid)
    h.close()
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == 11_000_000
    assert REDIRECT_BESIDE_POST in replies
    card = next(i for i, r in enumerate(replies) if "11" in r and "Sơn Trà" in r)
    assert replies.index(REDIRECT_BESIDE_POST) > card, "the Q1 sentence must come AFTER the summary card"


HOA_XUAN = "Cho thuê nhà 2 tầng Hoà Xuân 2PN giá 7tr"


def test_photos_with_one_kept_post_and_no_text_attach_after_the_window(monkeypatch, tmp_path):
    """LATEPHOTO unchanged: one candidate, no post text inside the window -> the photos attach to the kept post."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9532, "anh")
    run(play(h, uid, [chu(HOA_XUAN), photo(3, 60)], "532"))
    rows, replies = listings(uid), h.texts_to(uid)
    h.close()
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == 7_000_000
    assert not any("muốn ghép ảnh này vào" in r for r in replies)


def test_one_kept_post_with_photos_and_a_new_post_has_one_candidate(monkeypatch, tmp_path):
    """The kept post already owns photos, so it is not a candidate: the new post takes the next photos, no question."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9533, "anh")
    # PHOTOLATEST 1b (Khanh 01/12): a new home's text <= 120 s after the photos takes them over; 190 s keeps this case.
    run(play(h, uid, [chu(HOA_XUAN), photo(3, 60), chu("Căn hộ 2PN Blooming Bạch Đằng 16tr view cầu Rồng", 190)], "533"))
    rows, replies, kept = listings(uid), h.texts_to(uid), stored_texts(uid)
    h.close()
    assert not any("muốn ghép ảnh này vào" in r for r in replies)
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == 7_000_000 and holds(kept, "Blooming Bạch Đằng 16tr")


BLOOMING = "Căn hộ 2PN Blooming Bạch Đằng 16tr view cầu Rồng"


def test_two_kept_posts_without_photos_and_a_photo_ask_which_post(monkeypatch, tmp_path):
    """Q10 (Khanh 20/11, replaces owner 5/11): >= 2 kept posts WITHOUT photos -> ask, newest first, nothing created."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9541, "anh")
    run(play(h, uid, [chu(HOA_XUAN), chu(BLOOMING, 30), photo(1, 60)], "541"))
    expire_quiet(h, uid)
    rows, asks = listings(uid), [m for m in h.to(uid) if "muốn ghép ảnh này vào căn/bài nào" in (m["text"] or "")]
    h.close()
    assert not rows and len(asks) == 1
    lines = (asks[0]["text"] or "").split("\n")
    assert "Bạch Đằng" in next(x for x in lines if x.startswith("1."))


def test_photos_receipt_is_immediate_while_the_late_window_runs(monkeypatch, tmp_path):
    """PHOTOACK: the receipt goes out on arrival, not after the 5 s late-photo window."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9542, "anh")
    run(play(h, uid, [chu(HOA_XUAN)], "542"))
    before = len(h.texts_to(uid))

    async def go():
        for i in range(3):
            await h.photo(uid, f"AgADr20ack{i}")
    run(go())
    new = h.texts_to(uid)[before:]
    run(h.settle(uid))
    h.close()
    assert sum("Đã nhận ảnh" in r for r in new) == 1, new


def test_short_supplement_text_inside_the_window_closes_it_and_attaches(monkeypatch, tmp_path):
    """A short "giá 8tr" 2 s after the photos is not a new post: the photos attach to the kept post, no question,
    no listing made from photos + that fragment."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9543, "anh")
    run(play(h, uid, [chu(HOA_XUAN), photo(3, 60), chu("giá 8tr nha", 2)], "543"))
    rows, replies = listings(uid), h.texts_to(uid)
    h.close()
    assert len(rows) == 1 and "Hoà Xuân" in (rows[0]["raw_text"] or "")
    assert not any("muốn ghép ảnh này vào" in r for r in replies)


def test_loose_photos_in_a_row_make_one_question_and_one_tap_takes_them_all(monkeypatch, tmp_path):
    """Q11 (Khanh 20/11): 3 loose photos + 2 kept posts without photos -> ONE question; a 4th photo after the
    question joins it (no second question); one tap attaches all 4 to the chosen post."""
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9551, "anh")
    run(play(h, uid, [chu(HOA_XUAN), chu(BLOOMING, 30)], "551"))

    def asks():
        return [m for m in h.to(uid) if "muốn ghép" in (m["text"] or "") and "bài nào" in (m["text"] or "")]

    async def go():
        for i in range(3):
            await h.photo(uid, f"AgADq11_{i}")
    run(go())
    expire_quiet(h, uid)
    assert len(asks()) == 1, "3 ảnh lẻ liên tiếp phải gộp thành MỘT câu hỏi"
    run(h.photo(uid, "AgADq11_3"))
    assert len(asks()) == 1, "ảnh thứ 4 sau câu hỏi không được sinh câu hỏi thứ hai"
    pick = [b.callback_data for r in getattr(asks()[0].get("markup"), "inline_keyboard", []) for b in r
            if (b.callback_data or "").startswith("paste:pick:")]
    run(h.tap(uid, pick[0]))
    run(h.settle(uid))
    rows = listings(uid)
    h.close()
    assert len(rows) == 1 and rows[0]["parsed"].get("photo_count") == 4, rows
