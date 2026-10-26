"""GROUPC items L1, L2, L7: pasting a listing with photos costs at most 3 bot
messages and 2 taps, the bot does not ask "gửi đủ chưa" when text and photos are
both there, and a single missing field is asked once, naming the listing.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), real path bot.on_text + feat_intake.on_photo in
one event loop (windows shortened, order unchanged), full post of 12 fields + album
of 3 photos:
  1 reply "Em nhận text rồi! Đang đợi ảnh..." (bot.py:884-895 buffer),
  2 send "Em nhận được 1 đoạn text + 3 ảnh rồi. Anh gửi đủ chưa ạ? 🤔" + "✅ Đủ rồi,
    xử lý đi" / "📸 Đợi em gửi thêm" (feat_intake.py:268-286, asked whenever the
    buffer holds text AND photos: db/paste_drafts.py:153-156 keeps the other cases),
  tap 1 "Đủ rồi" -> edit "Ok, em đang xử lý... ⏳" (feat_intake.py:317),
  3 send summary + "✨ Anh có muốn thêm điểm nào…" + "➡️ Bỏ qua, tiếp tục"
    (utils.py:838); the summary has no "Cọc" and no "Thuê tối thiểu" line,
  tap 2 "Bỏ qua" -> edit summary + "✅ Đúng rồi, lưu tin" / "✏️ Sửa",
  tap 3 "Đúng rồi" -> edit "Đã lưu ✅ (…) Nhập tiếp căn nữa không?",
  4 send "Gợi ý bổ sung sau …", 5 send "✅ Đã lưu! 💡 Bấm ✍️ Viết bài đăng…".
  = 5 new messages, 3 taps, "Đã lưu" said twice (review 3.4: <= 3 messages, <= 2 taps).
Same post without "cọc 1 tháng" + 1 photo: same 3 taps, then "Ok anh, em lưu nháp
rồi nhé. Còn thiếu chút thông tin:" and the question "Cọc bao nhiêu tháng ạ?"
(feat_intake.py:1492) with chips; the question names neither the listing nor the
price; typed "cọc 1 tháng" saves (submitted, deposit 1) and sends the same two
extra messages. Photo then text 0.1 s later: "đủ chưa" asked as well.
The owner rule 20/10 (memory project-overflow-to-miniapp-20-10: more than 2 question
messages -> mini app form) keeps a single missing field in the bot (spec section 5).
"""
import pytest

import db
from gc_harness import (FULL_POST, OWNER, XF, GCHarness, find_button, labels,
                        new_messages, texts, to_user)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


SAVE_WORDS = ("Đúng rồi", "Lưu tin", "lưu tin", "Lưu")


def _paste(h, post, photos=3, album=True, photo_first=False):
    steps = []
    pics = [("photo", f"gc-p{i}", "gc-mg" if album and photos > 1 else None) for i in range(photos)]
    if photo_first:
        steps = pics + [("wait", 0.1), ("text", post)]
    else:
        steps = [("text", post)] + pics
    steps.append(("wait", 1.5))
    return h.run_steps(OWNER, steps, settle=1.0)


def _finish_by_saving(h, out):
    """Tap what the NEWEST bot screen offers, in the order a broker would (save,
    else skip the extra step, else "Đủ rồi"), until saved or nothing is offered.
    Returns all entries; taps are counted on h.taps."""
    entries, last = list(out), list(out)
    for _ in range(4):
        b = (find_button(last, *SAVE_WORDS) or find_button(last, "Bỏ qua, tiếp tục")
             or find_button(last, "Đủ rồi"))
        if b is None or not getattr(b, "callback_data", None):
            break
        last = h.run_steps(OWNER, [("tap", b.callback_data)], settle=1.5)
        entries += last
        if any("Đã lưu" in t for t in texts(last)) or any(
                "?" in t and "cọc" in t.lower() for t in texts(last)):
            break
    return entries


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_full_post_with_album_takes_three_messages_and_two_taps(h):
    before = h.listing_ids()
    out = _paste(h, FULL_POST)
    allout = _finish_by_saving(h, out)
    new = h.new_listing_ids(before)
    assert len(new) == 1 and db.get_listing(new[0])["status"] == "submitted", \
        f"setup: not saved: {[db.get_listing(i)['status'] for i in new]}"
    msgs = new_messages(allout)
    assert len(msgs) <= 3, f"{len(msgs)} new bot messages > 3: {[m['text'][:60] for m in msgs]}"
    assert h.taps <= 2, f"{h.taps} taps > 2"
    saved_said = [t for t in texts(allout) if "Đã lưu" in t]
    assert len(saved_said) == 1, f"'Đã lưu' said {len(saved_said)} times"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_summary_shows_deposit_and_minimum_lease(h):
    out = _paste(h, FULL_POST)
    allout = _finish_by_saving(h, out) if not any("tóm tắt" in t for t in texts(out)) else out
    summary = [t for t in texts(allout) if "tóm tắt" in t.lower()]
    assert summary, f"no summary: {texts(allout)}"
    s = summary[0]
    assert "Cọc" in s and "1 tháng" in s, f"summary misses the deposit: {s!r}"
    assert "tối thiểu" in s.lower() and "3 tháng" in s, f"summary misses the minimum lease: {s!r}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_text_and_album_together_are_not_asked_if_complete(h):
    out = _paste(h, FULL_POST)
    asked = [t for t in texts(out) if "đủ chưa" in t.lower()]
    assert not asked, f"asked 'đủ chưa' with text + album in hand: {asked}"
    assert any("tóm tắt" in t.lower() for t in texts(out)), \
        f"the summary must come without a tap: {texts(out)}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_photo_then_text_within_the_window_is_not_asked_if_complete(h):
    out = _paste(h, FULL_POST, photos=1, album=False, photo_first=True)
    asked = [t for t in texts(out) if "đủ chưa" in t.lower()]
    assert not asked, f"L7: photo then text 0.1 s later still asks: {asked}"
    assert any("tóm tắt" in t.lower() for t in texts(out)), texts(out)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_one_missing_field_is_asked_once_naming_the_listing_and_saves_on_answer(h):
    before = h.listing_ids()
    out = _paste(h, FULL_POST.replace("cọc 1 tháng, ", ""), photos=1, album=False)
    allout = _finish_by_saving(h, out)
    questions = [e for e in to_user(allout) if "cọc" in (e.get("text") or "").lower()
                 and "?" in (e.get("text") or "")]
    assert len(questions) == 1, f"one deposit question expected: {texts(allout)}"
    q = questions[0]["text"]
    new = h.new_listing_ids(before)
    assert len(new) == 1
    name = (db.get_listing(new[0])["parsed"].get("building_name") or "").strip()
    assert "12tr" in q and (not name or name in q), \
        f"the question must name the listing ({name!r}) and its price 12tr: {q!r}"
    taps_before = h.taps
    after = h.run_steps(OWNER, [("text", "cọc 1 tháng")], settle=1.5)
    l = db.get_listing(new[0])
    assert l["status"] == "submitted" and l["parsed"].get("deposit_months") == 1.0, \
        f"the answer must save: {l['status']} {l['parsed'].get('deposit_months')}"
    assert not any("?" in t for t in texts(after)), f"asked again after the answer: {texts(after)}"
    assert taps_before <= 2, f"{taps_before} taps before the question > 2"
    saved_said = [t for t in texts(after) if "Đã lưu" in t]
    assert len(saved_said) == 1, f"'Đã lưu' said {len(saved_said)} times after the answer"


def test_photo_alone_still_waits_for_the_text(h):
    """Control (green on main): a photo with no text is kept and the bot asks for
    the text (decision 21/10, db/paste_drafts.py:153); no listing, no summary."""
    before = h.listing_ids()
    out = h.run_steps(OWNER, [("photo", "gc-solo", None), ("wait", 1.5)], settle=1.0)
    assert not h.new_listing_ids(before)
    assert any("text" in t.lower() for t in texts(out)), texts(out)
    assert not any("tóm tắt" in t.lower() for t in texts(out))


def test_text_alone_is_kept_until_photos_come(h):
    """Control (green on main): no photo -> no listing saved, the post is kept."""
    before = h.listing_ids()
    h.run_steps(OWNER, [("text", FULL_POST), ("wait", 1.5)], settle=1.0)
    assert not [i for i in h.new_listing_ids(before)
                if db.get_listing(i)["status"] == "submitted"]


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_missing_field_question_speaks_with_the_broker_pronoun(h):
    """A broker who chose "chị": the question names the listing and never says "anh"
    (sentences take {Pn}/{pn} from db.brokers.broker_pronoun)."""
    import re
    db.update_broker(OWNER, pronoun="chị")
    before = h.listing_ids()
    out = _paste(h, FULL_POST.replace("cọc 1 tháng, ", ""), photos=1, album=False)
    allout = _finish_by_saving(h, out)
    qs = [t for t in texts(allout) if "cọc" in t.lower() and "?" in t]
    assert qs, texts(allout)
    new = h.new_listing_ids(before)
    name = (db.get_listing(new[0])["parsed"].get("building_name") or "").strip()
    assert name and name in qs[0], f"the question must name the listing {name!r}: {qs[0]!r}"
    assert not re.search(r"\banh\b", qs[0], re.I), f"'anh' for a broker who chose chị: {qs[0]!r}"
