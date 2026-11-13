"""SIMGAP acceptance (owner decisions 29/10 on four product gaps found by the E2E simulation).

L9  An English date "available from 2026-11-01" is the move-in date, never a unit number.
V5  The after-viewing question names the client (it said only "khách" since 4653277).
V6  After "Khách không đến" is recorded, the bot offers once to book again with that client.
C2  Adding a client in the bot: after the bedroom button, one message asks the area with
    5 common district buttons + "Bất kỳ khu nào"; typing another area still works.
"""
import datetime as dt
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness, buttons  # noqa: E402

import db  # noqa: E402
from ai import listing_ai  # noqa: E402

ROOT = HERE.parents[2]


@pytest.fixture
def h(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _btns(entry):
    return [(getattr(b, "text", "") or "", getattr(b, "callback_data", "") or "")
            for b in buttons(entry)]


def _last_shown(h, entries):
    """Text the broker sees after a tap: new messages, else the edited message."""
    texts = [(e.get("text") or "") for e in entries]
    return " ".join(texts)


# --- L9 ----------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "Studio apartment for rent in Son Tra, 8 million VND/month, available from 2026-11-01",
    "1BR apartment An Thuong, Ngu Hanh Son. 9,000,000 VND/month. Available from 2026-11-01.",
])
def test_english_date_is_move_in_not_unit_number(text):
    listing_ai._CACHE.clear()
    fields = listing_ai.read_listing(text)["fields"]
    assert fields.get("available_from") == "2026-11-01"
    assert fields.get("unit_number") in (None, "")


def test_real_unit_number_still_read():
    listing_ai._CACHE.clear()
    fields = listing_ai.read_listing(
        "Cho thuê căn hộ 2PN Monarchy Sơn Trà, căn 11-01, giá 15tr/tháng")["fields"]
    assert fields.get("unit_number") == "11-01"


# --- V5 ----------------------------------------------------------------------

def test_after_viewing_question_names_the_client(h):
    from reminders import feat_remind_viewings
    lid = h.listing()
    cid = h.client(name="Chị Lan Test")
    vid = h.viewing(cid, lid, client_name="Chị Lan Test")
    v = db.get_viewing(vid)
    text = feat_remind_viewings._feedback_text(v, dt.datetime.now(dt.timezone.utc))
    assert "Chị Lan Test" in text


def test_after_viewing_question_without_name_says_khach(h):
    from reminders import feat_remind_viewings
    lid = h.listing()
    cid = h.client(name="Khách Thử 01")
    vid = h.viewing(cid, lid, client_name="")
    v = dict(db.get_viewing(vid), client_name="")
    text = feat_remind_viewings._feedback_text(v, dt.datetime.now(dt.timezone.utc))
    assert "khách" in text.lower()


# --- V6 ----------------------------------------------------------------------

def _noshow(h):
    lid = h.listing()
    cid = h.client(name="Anh Minh Test")
    vid = h.viewing(cid, lid, client_name="Anh Minh Test")
    h.tap(OWNER, f"vw:noshow:{vid}")
    out = h.tap(OWNER, f"vw:noshow:y:{vid}")
    return cid, vid, out


def _edited(h):
    msg = getattr(h.last_query, "message", None)
    return msg


def test_noshow_offers_rebook_once(h):
    cid, vid, out = _noshow(h)
    assert db.get_viewing(vid)["status"] == "cancelled"
    msg = _edited(h)
    shown = " ".join([(e.get("text") or "") for e in out] + [getattr(msg, "text", "") or ""])
    markups = [e for e in out] + [{"markup": getattr(msg, "reply_markup", None)}]
    labels = [(t, d) for e in markups for t, d in _btns(e)]
    assert "không đến" in shown.lower()
    assert "Anh Minh Test" in shown
    rebook = [(t, d) for t, d in labels if "hẹn lại" in t.lower()]
    later = [(t, d) for t, d in labels if "để sau" in t.lower()]
    assert len(rebook) == 1 and len(later) == 1
    assert rebook[0][1] == f"vw:c:{cid}"          # the existing "Đặt lịch xem" flow for this client
    # "Để sau" closes the question without another ask
    after = h.tap(OWNER, later[0][1])
    msg = _edited(h)
    again = [(t, d) for e in list(after) + [{"markup": getattr(msg, "reply_markup", None)}]
             for t, d in _btns(e) if "hẹn lại" in t.lower()]
    assert again == []


def test_second_noshow_tap_does_not_ask_again(h):
    cid, vid, _ = _noshow(h)
    out = h.tap(OWNER, f"vw:noshow:y:{vid}")
    msg = _edited(h)
    labels = [t for e in list(out) + [{"markup": getattr(msg, "reply_markup", None)}] for t, _ in _btns(e)]
    assert not any("hẹn lại" in t.lower() for t in labels)


def test_noshow_client_still_in_followups(h):
    cid, vid, _ = _noshow(h)
    status, body = h.web("GET", "/api/today")
    assert status == 200
    assert str(cid) in repr(body)


def test_mini_app_offers_rebook_after_noshow():
    js = "\n".join(p.read_text(encoding="utf-8")
                   for p in (ROOT / "webapp" / "static" / "v2").glob("*.js"))
    assert "Hẹn lại" in js


# --- C2 ----------------------------------------------------------------------

AREAS = ("Hải Châu", "Sơn Trà", "Ngũ Hành Sơn", "Thanh Khê", "Cẩm Lệ")


def _start_req(h):
    h.ctx(OWNER).user_data["adding_client"] = {"step": "req", "name": "Khách C2 Test",
                                               "phone": "", "requirements": {}}


def _area_message(h, out):
    msg = _edited(h)
    entries = list(out) + [{"text": getattr(msg, "text", "") or "",
                            "markup": getattr(msg, "reply_markup", None)}]
    for e in reversed(entries):
        labels = [t for t, _ in _btns(e)]
        if sum(any(a in t for a in AREAS) for t in labels) >= 5:
            return e
    return None


def test_bedroom_button_then_area_buttons(h):
    _start_req(h)
    out = h.tap(OWNER, "clients:reqbed:2PN")
    entry = _area_message(h, out)
    assert entry is not None, "no message with the 5 area buttons after the bedroom button"
    labels = [t for t, _ in _btns(entry)]
    assert len(labels) <= 6
    assert any("bất kỳ" in t.lower() for t in labels)
    (data,) = [d for t, d in _btns(entry) if "Sơn Trà" in t]
    h.tap(OWNER, data)
    req = h.ctx(OWNER).user_data["adding_client"].get("requirements") or {}
    assert req.get("district") == "Sơn Trà" or "Sơn Trà" in (req.get("districts") or [])
    assert req.get("bedrooms") == 2 or 2 in (req.get("accepted_bedrooms") or [])
    # then the budget is typed and both choices are kept
    h.text(OWNER, "dưới 10tr")
    req = h.ctx(OWNER).user_data["adding_client"].get("requirements") or {}
    assert req.get("max_price") == 10_000_000
    assert req.get("district") == "Sơn Trà" or "Sơn Trà" in (req.get("districts") or [])


def test_any_area_button_sets_no_area(h):
    _start_req(h)
    out = h.tap(OWNER, "clients:reqbed:2PN")
    entry = _area_message(h, out)
    assert entry is not None
    (data,) = [d for t, d in _btns(entry) if "bất kỳ" in t.lower()]
    h.tap(OWNER, data)
    req = h.ctx(OWNER).user_data["adding_client"].get("requirements") or {}
    assert not req.get("district") and not req.get("districts")


def test_typed_area_still_works_after_bedroom_button(h):
    _start_req(h)
    h.tap(OWNER, "clients:reqbed:2PN")
    h.text(OWNER, "Liên Chiểu dưới 8tr")
    req = h.ctx(OWNER).user_data["adding_client"].get("requirements") or {}
    assert req.get("district") == "Liên Chiểu" or "Liên Chiểu" in (req.get("districts") or [])
    assert req.get("max_price") == 8_000_000
