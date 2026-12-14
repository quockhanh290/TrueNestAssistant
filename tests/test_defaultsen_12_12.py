"""DEFAULTSEN 12/12: the one-time "4 usual terms" question (intake/defaults_onboard.py) speaks English to a broker who
chose English (core.broker_lang) and stays exactly as before (Vietnamese) for everyone else. Covers the question text,
the button labels, every step, C2 / C3, the settings button and the toast after a tap."""
import pathlib
import sys

import pytest

ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
sys.path.insert(0, str(ACC))
sys.path.insert(0, str(ACC / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402
from test_defaults1_bot import _paste, _save, _btns  # noqa: E402

from core import broker_lang  # noqa: E402
from intake import defaults_onboard as DO  # noqa: E402

PICKS = ["2", "6", "allowed", "now"]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _set_lang(lang):
    from db.core import set_broker_ui_lang
    set_broker_ui_lang(OWNER, lang)
    broker_lang.forget(OWNER)


def _labels(entry):
    return [t for t, _ in _btns(entry)]


def _last_edit(out):
    return [e for e in out if e.get("kind") == "edit"][-1]


def _question_entry(out, decline):
    return [e for e in out if any(decline in t.lower() for t in _labels(e))][-1]


def test_en_broker_sees_english_question_buttons_and_steps(h):
    _set_lang("en")
    lid, _ = _paste(h, "rid13")
    q = _question_entry(_save(h, lid), "don't use defaults")
    assert q["text"].startswith(DO.C1_INTRO["en"]) and q["text"].endswith(DO.C1_STEP["en"][0])
    assert "Ask per listing" in _labels(q) and "Deposit: 2 months" in _labels(q) and "No deposit" in _labels(q)
    assert not any("Cọc" in t or "Hỏi từng căn" in t or "Không dùng" in t for t in _labels(q))
    step2 = _last_edit(h.tap(OWNER, DO._data(1, PICKS[:1], lid)))
    assert step2["text"].endswith(DO.C1_STEP["en"][1]) and "Minimum lease: 6 months" in _labels(step2)
    step3 = _last_edit(h.tap(OWNER, DO._data(2, PICKS[:2], lid)))
    assert step3["text"].endswith(DO.C1_STEP["en"][2]) and "Pets allowed" in _labels(step3)
    step4 = _last_edit(h.tap(OWNER, DO._data(3, PICKS[:3], lid)))
    assert step4["text"].endswith(DO.C1_STEP["en"][3]) and "Available now" in _labels(step4)
    done = _last_edit(h.tap(OWNER, DO._data(4, PICKS, lid)))
    assert done["text"] == DO.C2["en"].format(
        list="Deposit: 2 months, Minimum lease: 6 months, Pets allowed, Available now")


def test_en_broker_decline_and_toast_in_english(h):
    _set_lang("en")
    lid, _ = _paste(h, "rid13")
    _save(h, lid)
    c3 = _last_edit(h.tap(OWNER, f"{DO.PREFIX}n:-:{lid}"))
    assert c3["text"].startswith("OK, no defaults.")
    assert "⚙️ Open default settings" in _labels(c3)
    h.tap(OWNER, f"{DO.PREFIX}n:-:{lid}")
    assert h.last_query.answers[-1]["text"] == DO.DONE_ALREADY["en"]


def test_vi_broker_sees_vietnamese_as_before(h):
    _set_lang("vi")
    lid, _ = _paste(h, "rid13")
    q = _question_entry(_save(h, lid), "không dùng mặc định")
    assert q["text"].endswith(DO.C1_STEP["vi"][0]) and "Set your 4" not in q["text"]
    assert "Hỏi từng căn" in _labels(q) and "Không dùng mặc định" in _labels(q) and "Cọc 2 tháng" in _labels(q)
    done = _last_edit(h.tap(OWNER, DO._data(4, PICKS, lid)))
    assert done["text"].startswith("Đã lưu mặc định: Cọc 2 tháng, Thuê tối thiểu 6 tháng")
    h.tap(OWNER, DO._data(4, PICKS, lid))
    assert h.last_query.answers[-1]["text"] == DO.DONE_ALREADY["vi"]
