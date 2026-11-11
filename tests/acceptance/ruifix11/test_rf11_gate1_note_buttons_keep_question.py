"""RUIFIX11 gate-1 (Opus, 11/11/2026). Spec _spec_ruifix11.md item 1: "Nút khác: theo đúng luật RUIFIX9 - nút nào
làm hết chờ ghi chú thì cũng xoá văn bản giữ". The RUIFIX9 rule keeps the note wait for the note button (rb:dm) (and a
same-home tag rb:dt, not covered here: its tap path is unresolved at gate-1). That tap does not leave the question, so its buttons
must still work afterwards. Meaning only (G10): notes read from renter_debrief, buttons by renter_text label."""
import pytest

import rf11_harness  # noqa: F401
from rf11_harness import REQUEST_LIKE, Asked
from rui6_harness import app, rw  # noqa: F401


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def test_gate1_note_button_keeps_the_question(app, rw):
    a = Asked(app, rw)
    a.r.tap(a.note_data)
    a.press(a.save)
    assert a.notes(rw) == [REQUEST_LIKE], ("the note button (keeps the note wait, RUIFIX9) dropped the question",
                                           a.notes(rw))
