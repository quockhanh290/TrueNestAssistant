"""UX luồng bot môi giới, lượt A (spec docs/specs/ux-broker-flow-2026-11-24.md, mục A1-A4).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests;
make them pass by changing product code only.

Built on the GROUPB harness (temporary SQLite per test, fake bot, real bot.on_callback / bot.on_text).
Buttons are read from what the bot sent, never from a guessed callback format.
"""
import asyncio
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "groupb"))

import db  # noqa: E402
from gb_harness import OWNER, Harness, buttons, labels, stored, to_user  # noqa: E402

PASTE = ("Cho thuê căn hộ 2 phòng ngủ Sơn Trà, đường Hà Bổng, toà Probe Tower. "
         "Giá 9.5 triệu/tháng. Diện tích 40m2, 1 WC, full nội thất. Trống từ "
         "01/11/2026. Thuê tối thiểu 6 tháng, cọc 1 tháng. Cho nuôi thú cưng. "
         "Liên hệ 0905123456")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _all_buttons(entries):
    return [b for e in to_user(entries) for b in buttons(e)]


def _button(entries, *words):
    for b in reversed(_all_buttons(entries)):
        label = (b.text or "").lower()
        if any(w.lower() in label for w in words):
            return b
    return None


def _has_cb(entries, prefix):
    return any((getattr(b, "callback_data", None) or "").startswith(prefix) for b in _all_buttons(entries))


def _capped(entries):
    for e in to_user(entries):
        rows = getattr(e.get("markup"), "inline_keyboard", None) or []
        assert sum(len(r) for r in rows) <= 6, labels(e)
        assert all(len(r) <= 3 for r in rows), labels(e)


def _draft(h):
    """Paste PASTE, close the highlights stage: the summary card is waiting for 'Đúng rồi'."""
    from intake import feat_intake
    buf = {"chat_id": OWNER, "texts": [PASTE], "photos": ["ux-p1", "ux-p2", "ux-p3"]}

    async def go():
        await feat_intake._process_buffer(OWNER, buf, h.ctx(OWNER))
        await h._drain()
    asyncio.run(go())
    lid = (h.ctx(OWNER).user_data.get("confirming") or {}).get("listing_id")
    assert lid, "setup: no summary card"
    h.tap(OWNER, f"cfm:hl_done:{lid}")
    return lid


def _district(lid):
    return (stored(lid) or {}).get("district")


# ---------------------------------------------------------------- A1 đổi khu vực

def test_a1_area_question_has_district_buttons_and_keep(h):                     # RED
    lid = _draft(h)
    out = h.tap(OWNER, f"cfm:area:{lid}")
    names = [b.text for b in _all_buttons(out)]
    for d in ("Hải Châu", "Sơn Trà", "Ngũ Hành Sơn"):
        assert any(d in n for n in names), names
    assert any("Giữ nguyên" in n for n in names), names
    _capped(out)


def test_a1_tapping_a_district_saves_it_and_brings_the_card_back(h):            # RED
    lid = _draft(h)
    out = h.tap(OWNER, f"cfm:area:{lid}")
    pick = _button(out, "Hải Châu")
    assert pick is not None, [b.text for b in _all_buttons(out)]
    after = h.tap(OWNER, pick.callback_data)
    assert _district(lid) == "Hải Châu"
    assert _has_cb(after, f"cfm:save:{lid}"), "the summary card with its save button did not come back"
    assert not (h.ctx(OWNER).user_data.get("confirming") or {}).get("awaiting_area")


def test_a1_keep_changes_nothing_and_brings_the_card_back(h):                   # RED
    lid = _draft(h)
    before = _district(lid)
    out = h.tap(OWNER, f"cfm:area:{lid}")
    keep = _button(out, "Giữ nguyên")
    assert keep is not None
    after = h.tap(OWNER, keep.callback_data)
    assert _district(lid) == before
    assert _has_cb(after, f"cfm:save:{lid}")
    assert not (h.ctx(OWNER).user_data.get("confirming") or {}).get("awaiting_area")


def test_a1_typing_dung_roi_while_asked_for_area_saves_the_post(h):              # RED
    lid = _draft(h)
    h.tap(OWNER, f"cfm:area:{lid}")
    h.text(OWNER, "đúng rồi")
    assert db.get_listing(lid)["status"] == "submitted", "'đúng rồi' was swallowed by the area question"


def test_a1_unknown_area_text_offers_the_buttons_again(h):                       # RED
    lid = _draft(h)
    h.tap(OWNER, f"cfm:area:{lid}")
    out = h.text(OWNER, "khu gần biển")
    assert "chưa nhận ra" in "\n".join(e.get("text") or "" for e in to_user(out))
    assert _button(out, "Giữ nguyên") is not None
    assert _button(out, "Hải Châu") is not None


def test_a1_typed_district_still_works(h):                                       # GUARD
    lid = _draft(h)
    h.tap(OWNER, f"cfm:area:{lid}")
    out = h.text(OWNER, "Hải Châu")
    assert _district(lid) == "Hải Châu"
    assert _has_cb(out, f"cfm:save:{lid}")


def test_a1_area_buttons_of_a_saved_post_do_nothing(h):                         # RED
    lid = _draft(h)
    out = h.tap(OWNER, f"cfm:area:{lid}")
    pick = _button(out, "Hải Châu")
    assert pick is not None
    h.tap(OWNER, f"cfm:save:{lid}")
    assert db.get_listing(lid)["status"] == "submitted"
    h.tap(OWNER, pick.callback_data)
    assert _district(lid) == "Sơn Trà", "a district button of a saved post still wrote the area"


# ---------------------------------------------------------------- A2 Bỏ qua sau khi lưu

def _saved_with_skip(h):
    lid, out = h.bot_save_listing(PASTE)
    skip = _button(out, "Bỏ qua")
    assert skip is not None, "setup: the save message has no 'Bỏ qua' button"
    return lid, skip


def test_a2_skip_says_so_and_drops_only_its_button(h):                           # RED
    lid, skip = _saved_with_skip(h)
    out = h.tap(OWNER, skip.callback_data)
    edits = [e for e in to_user(out) if e["kind"] == "edit"]
    assert edits, "Bỏ qua changed nothing on screen"
    text = edits[-1]["text"] or ""
    assert "Đã lưu ✅" in text and "bỏ qua phần điện nước" in text.lower(), text
    names = labels(edits[-1])
    assert not any("Bỏ qua" in n for n in names), names
    assert any("Nhập tiếp" in n for n in names) and any("Xong" in n for n in names), names
    ud = h.ctx(OWNER).user_data
    assert "optional_followup" not in ud and not (ud.get("awaiting") or {}).get("optional_followup")


def test_a2_second_skip_does_not_replace_the_message(h):                        # RED
    lid, skip = _saved_with_skip(h)
    h.tap(OWNER, skip.callback_data)
    again = h.tap(OWNER, skip.callback_data)
    assert not [e for e in to_user(again) if e["kind"] in ("edit", "send", "reply")], again
    assert any("rồi" in (a.get("text") or "") for a in h.last_query.answers), h.last_query.answers


def test_a2_typed_fee_after_save_still_works(h):                                 # GUARD
    lid, _skip = _saved_with_skip(h)
    h.text(OWNER, "3500")
    assert stored(lid).get("electricity_price"), stored(lid)


# ---------------------------------------------------------------- A3 sửa deal

def _deal(h):
    from listings import write_core
    cid = h.client(name="Chị Lan")
    res = write_core.record_deal(OWNER, client_id=cid, commission_vnd=10_000_000)
    assert res.get("ok"), res
    return res["deal_id"]


def _preview(h, deal_id, typed):
    h.tap(OWNER, f"deal:amt:{deal_id}")
    out = h.text(OWNER, typed)
    save = _button(out, "Lưu")
    cancel = _button(out, "Hủy")
    assert save is not None and cancel is not None, [e.get("text") for e in out]
    return save, cancel


def test_a3_old_preview_save_does_not_save_the_new_value(h):                    # RED
    deal_id = _deal(h)
    old_save, _ = _preview(h, deal_id, "15tr")
    _preview(h, deal_id, "20tr")
    out = h.tap(OWNER, old_save.callback_data)
    assert db.get_deal(deal_id)["commission_vnd"] != 20_000_000, "old Lưu saved the newer value"
    assert "cũ" in "\n".join(e.get("text") or "" for e in to_user(out))


def test_a3_old_preview_save_keeps_the_new_preview_alive(h):                    # GUARD
    deal_id = _deal(h)
    old_save, _ = _preview(h, deal_id, "15tr")
    new_save, _ = _preview(h, deal_id, "20tr")
    h.tap(OWNER, old_save.callback_data)
    h.tap(OWNER, new_save.callback_data)
    assert db.get_deal(deal_id)["commission_vnd"] == 20_000_000


def test_a3_old_preview_cancel_keeps_the_new_preview_alive(h):                  # RED
    deal_id = _deal(h)
    _, old_cancel = _preview(h, deal_id, "15tr")
    new_save, _ = _preview(h, deal_id, "20tr")
    h.tap(OWNER, old_cancel.callback_data)
    h.tap(OWNER, new_save.callback_data)
    assert db.get_deal(deal_id)["commission_vnd"] == 20_000_000


def test_a3_save_returns_to_the_deal_card(h):                                    # RED
    deal_id = _deal(h)
    save, _ = _preview(h, deal_id, "15tr")
    out = h.tap(OWNER, save.callback_data)
    assert db.get_deal(deal_id)["commission_vnd"] == 15_000_000
    edits = [e for e in to_user(out) if e["kind"] == "edit"]
    assert edits
    text = edits[-1]["text"] or ""
    assert "Đã sửa" in text and "Hoa hồng" in text and "Chị Lan" in text, text
    cbs = [b.callback_data for b in buttons(edits[-1])]
    assert f"deal:amt:{deal_id}" in cbs and f"deal:del:{deal_id}" in cbs, cbs


def test_a3_single_edit_still_saves(h):                                          # GUARD
    deal_id = _deal(h)
    save, _ = _preview(h, deal_id, "12tr")
    h.tap(OWNER, save.callback_data)
    assert db.get_deal(deal_id)["commission_vnd"] == 12_000_000


# ---------------------------------------------------------------- A4 kết quả khớp 5 căn

def _five(h):
    for i in range(5):
        h.listing(price_vnd=9_000_000 + i * 300_000, area_m2=40.0 + i * 5)
    return h.client(name="Chị Lan")


def test_a4_five_matches_page_one_has_three_sends_and_more(h):                  # RED
    cid = _five(h)
    out = h.tap(OWNER, f"client:match:{cid}")
    page = [e for e in to_user(out) if e["kind"] == "edit"][-1]
    text = page["text"] or ""
    assert "1-3" in text, text
    assert "\n4. " not in text, "page 1 lists item 4"
    sends = [b for b in buttons(page) if (b.callback_data or "").startswith("client:send:")]
    assert len(sends) == 3, labels(page)
    more = _button([page], "Thêm 2")
    assert more is not None and more.callback_data, labels(page)
    _capped([page])


def test_a4_more_shows_items_four_and_five_with_send_buttons(h):                # RED
    cid = _five(h)
    out = h.tap(OWNER, f"client:match:{cid}")
    page1 = [e for e in to_user(out) if e["kind"] == "edit"][-1]
    more = _button([page1], "Thêm")
    assert more is not None and more.callback_data, labels(page1)
    out2 = h.tap(OWNER, more.callback_data)
    page2 = [e for e in to_user(out2) if e["kind"] == "edit"][-1]
    assert "\n4. " in (page2["text"] or "") and "\n5. " in (page2["text"] or ""), page2["text"]
    ids1 = {cb for cb in (b.callback_data for b in buttons(page1)) if cb.startswith("client:send:")}
    ids2 = {cb for cb in (b.callback_data for b in buttons(page2)) if cb.startswith("client:send:")}
    assert len(ids2) == 2 and not (ids1 & ids2), (ids1, ids2)
    assert _button([page2], "1-3") is not None, labels(page2)
    _capped([page2])


def test_a4_three_matches_have_no_paging(h):                                     # GUARD
    for i in range(3):
        h.listing(price_vnd=9_000_000 + i * 300_000, area_m2=40.0 + i * 5)
    cid = h.client(name="Chị Lan")
    out = h.tap(OWNER, f"client:match:{cid}")
    page = [e for e in to_user(out) if e["kind"] == "edit"][-1]
    sends = [b for b in buttons(page) if (b.callback_data or "").startswith("client:send:")]
    assert len(sends) == 3, labels(page)
    assert _button([page], "Thêm") is None
    _capped([page])
