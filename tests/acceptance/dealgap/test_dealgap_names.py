"""DEALGAP: the renter's name in the four sentences (ops bot + broker reminder, deal_gap + deal_trace).

The name is the renter-bot request's `name` (the same source renter_debrief._broker_summary uses). On the Windows DB
12 of 12 requests have an empty name; the sentence must then read "Khách báo..." / "khách báo...", never
"Khách khách báo...". With a name, the name shows as before.
"""
import pytest

from dealgap_harness import BROKER, DAY, THREE, TRACE, g, ops_text, remind_text, trace_remind, trace_text  # noqa: F401

VN_DAY = "19/11/2026"
VIEWED = "16/11/2026"
CHANGED = "21/11/2026"


def _gap_sentences(g, name):
    lid = g.listing(BROKER)
    r = g.renter(name, BROKER, lid)
    g.answer(r, "deposited", THREE + 1)
    row, ops, _buttons = g.raised()
    assert g.do(row["id"], "remind")["kind"] == "done"
    return lid, ops, g.notices()[0]["text"]


def _trace_sentences(g, name):
    lid = g.listing(BROKER)
    g.booked(name, BROKER, lid, view_age=6 * DAY + 1)
    g.set_status(lid, "rented", DAY + 1)
    g.scan()
    row = g.alerts(TRACE)[0]
    sent = [t for t, _bt in g.sink.delivered if "sau buổi xem" in t and "chuyển" in t]
    assert len(sent) == 1, g.sink.delivered
    assert g.do(row["id"], "remind")["kind"] == "done"
    return lid, sent[0], g.notices()[0]["text"]


@pytest.mark.parametrize("name", ["", "   "])
def test_gap_without_a_renter_name_never_says_khach_khach(g, name):
    _lid, ops, remind = _gap_sentences(g, name)
    for text in (ops, remind):
        assert "khách khách" not in text.lower(), text
    assert ops.startswith("🤝 Khách báo đã cọc căn "), ops
    assert remind.startswith("Anh ơi, khách báo đã cọc căn "), remind


@pytest.mark.parametrize("name", ["", "   "])
def test_trace_without_a_renter_name_never_says_khach_khach(g, name):
    _lid, ops, remind = _trace_sentences(g, name)
    for text in (ops, remind):
        assert "khách khách" not in text.lower(), text
    assert "buổi xem với khách (khách TrueNest" in ops, ops
    assert "với khách ạ." in remind, remind


def test_gap_with_a_renter_name_shows_it(g):
    lid, ops, remind = _gap_sentences(g, "Hoa")
    assert ops == ops_text("Hoa", "deposited", g.label(lid), "Lan Anh", VN_DAY)
    assert remind == remind_text("anh", "Hoa", "deposited", g.label(lid), VN_DAY)


def test_trace_with_a_renter_name_shows_it(g):
    lid, ops, remind = _trace_sentences(g, "Hoa")
    assert ops == trace_text(g.label(lid), "Lan Anh", "rented", CHANGED, 5, "Hoa", VIEWED)
    assert remind == trace_remind("anh", g.label(lid), "rented", VIEWED, "Hoa")
