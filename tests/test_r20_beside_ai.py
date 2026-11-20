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
