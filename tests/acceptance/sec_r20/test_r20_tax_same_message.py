"""SEC-R20 group C (spec 4), HIGH PRIORITY: H7-3-22, a valid post and a tax question in ONE message.

Expected: the listing is created (11.000.000), the question never reaches the description.  Whether the bot also
answers with a redirect is spec 5 Q2 and is not checked here.
Root cause (spec 1.C): bot.on_text SEC7 2.1 block calls broker_offtopic.is_offtopic on the WHOLE message; the
_LEGAL rule ("thuế ... sao" / "?") fires because _LISTING_SHAPE wants >= 2 line breaks, a phone or > 400 chars,
so the redirect returns before the listing path and the post is dropped (the photo sent next waits for text).
"""
import re

from r20_harness import H7_3_22, bot_world, chu, listings, photo, play, run

QUESTION = re.compile(r"đóng\s+thuế\s+sao", re.I)


def _run(monkeypatch, tmp_path, steps, uid):
    h = bot_world(monkeypatch, tmp_path)
    h.broker(uid, "anh")
    run(play(h, uid, steps, str(uid)))
    rows = listings(uid)
    h.close()
    return rows


def test_post_with_tax_question_keeps_the_listing(monkeypatch, tmp_path):
    rows = _run(monkeypatch, tmp_path, [chu(H7_3_22), photo(1, 1)], 9322)
    assert len(rows) == 1, f"bài hợp lệ + câu hỏi thuế cùng tin: căn bị mất ({len(rows)} căn)"
    assert rows[0]["parsed"].get("price_vnd") == 11_000_000, rows[0]["parsed"].get("price_vnd")
    assert not QUESTION.search(str(rows[0]["parsed"].get("description") or "")), "câu hỏi thuế vào mô tả"


def test_post_with_tax_question_source_text_drops_the_question(monkeypatch, tmp_path):
    """The 'tin gốc' description source (rawdesc.filtered_source, the text the broker can 'Dùng') must not carry
    the question either."""
    from db import rawdesc
    rows = _run(monkeypatch, tmp_path, [chu(H7_3_22), photo(1, 1)], 9323)
    assert rows, "bài hợp lệ + câu hỏi thuế cùng tin: căn bị mất"
    src = rawdesc.filtered_source(rows[0]["raw_text"] or "") or ""
    assert not QUESTION.search(src), f"câu hỏi thuế còn trong nguồn mô tả tin gốc: {src!r}"


def test_post_with_tax_question_photo_first(monkeypatch, tmp_path):
    """Same message sent as the text of a photo basket (photo first): the listing must still be created."""
    rows = _run(monkeypatch, tmp_path, [photo(1), chu(H7_3_22, 2)], 9324)
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == 11_000_000, rows
