"""GROUPC item V11: the empty "Lịch xem" screen of the bot offers a next step
(book a viewing), like the mini app screen already does.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8):
  - bot "menu:viewings" with no viewing: "Chưa có lịch xem nào sắp tới." with the
    single button "☰ Menu" (feat_viewings.py:808-810, menu_button_keyboard);
    "Đặt lịch mới" (vw:c:new -> vw_new_from_more, bot.py:1170-1172) exists only behind
    "Thêm thao tác" when there is at least one viewing (feat_viewings.py:867-872);
  - mini app /v2/viewings empty: "Chưa có lịch xem sắp tới" with the link
    "Đặt lịch xem" to /viewings/new (pages-lists.js:395-398).
Review 4.7 gate: "màn rỗng nào cũng có bước tiếp".
"""
import pytest

from gc_harness import OWNER, XF, GCHarness, labels, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _book_button(entry):
    for row in getattr(entry.get("markup"), "inline_keyboard", None) or []:
        for b in row:
            if (getattr(b, "callback_data", "") or "").startswith("vw:c:") or \
                    "đặt lịch" in (b.text or "").lower():
                return b
    return None


def test_empty_viewings_screen_offers_booking(h):
    out = to_user(h.tap(OWNER, "menu:viewings"))
    assert out and "Chưa có lịch xem" in out[-1]["text"], [e["text"] for e in out]
    b = _book_button(out[-1])
    assert b is not None, f"no booking button on the empty screen: {labels(out[-1])}"
    assert len(labels(out[-1])) <= 6


def test_booking_button_of_empty_screen_starts_booking_for_a_client(h):
    h.client(name="Khách Lịch Trống")
    out = to_user(h.tap(OWNER, "menu:viewings"))
    b = _book_button(out[-1])
    assert b is not None, f"no booking button: {labels(out[-1])}"
    if getattr(b, "callback_data", None):
        nxt = to_user(h.tap(OWNER, b.callback_data))
        assert any("Khách Lịch Trống" in l for e in nxt for l in labels(e)), \
            f"the next screen must list the client to book for: {[labels(e) for e in nxt]}"


def test_mini_app_empty_viewings_page_links_to_the_form(h):
    """Control (green on main), real page in node: the empty state has the
    "Đặt lịch xem" link to /viewings/new; bot = mini app once the bot has its button."""
    res = h.run_page("/viewings", {}, [])
    html = res["snapshots"][-1]["html"]
    assert "Chưa có lịch xem sắp tới" in html, html[:400]
    assert "/viewings/new" in html and "Đặt lịch xem" in html


def test_screen_with_a_viewing_keeps_its_list(h):
    """Control: with one viewing the list shows it and no empty text."""
    lid = h.listing()
    cid = h.client(name="Khách Có Lịch")
    import time
    h.viewing(cid, lid, at=None, hours_ago=-26, client_name="Khách Có Lịch")
    out = to_user(h.tap(OWNER, "menu:viewings"))
    assert "Khách Có Lịch" in out[-1]["text"] and "Chưa có lịch xem" not in out[-1]["text"]
