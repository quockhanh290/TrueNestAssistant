"""Page side of "Bỏ tin mới, giữ căn cũ" + "Căn này vẫn còn trống?" (Khanh 20/11), /v2/dupupdate/<token>.

Real mini app in headless Chromium (the L4 page harness), real Nhà Tốt ads of Da Nang.
  - a pair with changes: a link "Bỏ tin mới, giữ căn cũ" at the end of the content; tapping it asks the
    question (Telegram popup, or in the page when there is none); the answer posts action keepold;
  - an identical repost: the page shows the question straight away;
  - still at most two bottom buttons; a 401 on the answer keeps the screen.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupupdate2_keepold -q -p no:cacheprovider
"""
import sys
from pathlib import Path

L4 = Path(__file__).resolve().parents[1] / "dupupdate2_l4"
if str(L4) not in sys.path:
    sys.path.insert(0, str(L4))

import db  # noqa: E402
import test_l4_page as t  # noqa: E402
from test_l4_page import h, pages  # noqa: E402,F401  (fixtures)

QUESTION = "Căn này vẫn còn trống phải không ạ?"


def identical():
    from db import listing_dupupdate as dupupdate
    old_parsed = t.parsed_of(t.PAIR_A[0])
    old_id = t.seed(t.PAIR_A[0], "ok", parsed=old_parsed)
    new_id = t.seed(t.PAIR_A[0], "nk", parsed=dict(old_parsed))   # the very same post and photos
    return old_id, new_id, dupupdate.create_duplicate_hold_once(t.ME, new_id, [old_id])["token"]


def keepold_posts(p):
    return [b for path, b in p.posts if path.endswith("/keepold")]


def gone(new_id):
    row = db.get_listing(new_id)
    return row is None or row.get("status") == "deleted"


def buttons(p):
    return p.m.page.locator(".view:not([hidden]) .actionbar__btn:visible").count()


def test_1_link_at_the_end_asks_then_rented_drops_new_and_marks_old(h, pages):
    old, new, token = t.question(t.PAIR_D)
    p = pages()
    t.open_screen(p, token)
    assert not p.m.has("[data-dupu-ask]"), "có thay đổi thì chưa hỏi ngay"
    link = p.eval("[data-dupu-keepold]", "els => els.map(e => e.innerText.trim())")
    assert link == ["Bỏ tin mới, giữ căn cũ"], link
    assert buttons(p) <= 2
    # Telegram popup (platform layer, showPopup): the broker picks "Đã thuê"
    p.m.page.evaluate("() => { window.__popups = []; window.Telegram.WebApp.showPopup = function (o, cb) {"
                      " window.__popups.push(o); cb('r'); }; }")
    p.m.tap("[data-dupu-keepold]", "tap the link")
    p.m.page.wait_for_timeout(600)
    popups = p.m.page.evaluate("() => window.__popups")
    assert popups and popups[0]["message"] == QUESTION, popups
    assert [b.get("text") for b in popups[0]["buttons"] if b.get("text")] == ["Còn trống", "Đã thuê"], popups
    sent = keepold_posts(p)
    assert sent and sent[-1] == {"old_id": old, "available": False}, sent
    assert db.get_listing(old)["status"] == "rented"
    assert gone(new)
    assert db.get_listing(old)["parsed"]["price_vnd"] == 17_000_000.0, "căn cũ không bị gộp"


def test_2_identical_repost_shows_the_question_straight_away_and_still_free_keeps_old(h, pages):
    old, new, token = identical()
    p = pages()
    t.open_screen(p, token)
    p.m.wait("[data-dupu-ask]", "question straight away")
    assert not p.m.has("[data-dupu-keepold]")
    assert buttons(p) <= 2
    p.m.tap('[data-dupu-free="a"]', "answer still free")
    p.m.page.wait_for_timeout(600)
    sent = keepold_posts(p)
    assert sent and sent[-1]["available"] is True, sent
    row = db.get_listing(old)
    assert row["status"] in ("submitted", "available"), row["status"]
    assert row.get("confirmed_at"), "còn trống thì đặt lại confirmed_at"
    assert gone(new)


def test_3_session_expired_on_answer_keeps_the_screen(h, pages):
    old, new, token = identical()
    p = pages(fail={r"POST /api/canxem/dup/.*/keepold": 401})
    t.open_screen(p, token)
    p.m.wait("[data-dupu-ask]", "question")
    p.m.tap('[data-dupu-free="r"]', "answer rented")
    p.m.page.wait_for_timeout(500)
    assert p.m.has("[data-dupu-page]")
    assert db.get_listing(old)["status"] != "rented"
    assert not gone(new)
