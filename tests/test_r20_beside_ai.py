"""SEC-R20 Q4 / Q5 (Khanh 20/11), written by the coder: the AI pass for a line the rules cannot place, and no strike
for an off-topic line typed next to a valid post.  The model answer is FAKED (ai.offtopic_ai.classify), no network."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "sec_r20"))

from r20_harness import MONARCHY, REDIRECT_BESIDE_POST, bot_world, chu, holds, listings, photo, play, run, stored_texts  # noqa: E402
from sec3b_harness import events  # noqa: E402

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
    run(play(h, uid, [chu(HOA_XUAN), photo(3, 60), chu("Căn hộ 2PN Blooming Bạch Đằng 16tr view cầu Rồng", 70)], "533"))
    rows, replies, kept = listings(uid), h.texts_to(uid), stored_texts(uid)
    h.close()
    assert not any("muốn ghép ảnh này vào" in r for r in replies)
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == 7_000_000 and holds(kept, "Blooming Bạch Đằng 16tr")
