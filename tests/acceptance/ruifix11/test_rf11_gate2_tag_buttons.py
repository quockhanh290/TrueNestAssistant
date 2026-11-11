"""RUIFIX11 gate-2 (Opus, 11/11/2026). Spec _spec_ruifix11.md item 1 ("theo đúng luật RUIFIX9"): a tag button of the
SAME home (rb:dt:<tail>:<home>:<code>) keeps the note wait, so it must not drop the held note-or-request text; a tag
button of ANOTHER home ends the note wait, so the question's buttons answer "stale" afterwards.
Meaning only (G10): notes read from renter_debrief, "stale" is the renter_text kind for dead buttons."""
import pytest

import rf11_harness  # noqa: F401
from rf11_harness import REQUEST_LIKE, Asked
from rui6_harness import app, rw  # noqa: F401


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def _same_home_tag(a):
    prefix = "rb:dt:" + a.rid[3:] + ":" + a.home + ":"
    for e in a.r.sess.tapper.out:
        for row in getattr(e.get("markup"), "inline_keyboard", None) or []:
            for btn in row:
                data = str(getattr(btn, "callback_data", "") or "")
                if data.startswith(prefix):
                    return data
    return None


def _other_home(app, a):
    from cb3_harness import home_keys, page_of
    from s9one_harness import L
    keys = home_keys(page_of(app, a.rid), L)
    assert a.home in keys, ("harness: home keys of the page match the callback home key", a.home, keys)
    others = [k for k in keys if k != a.home]
    assert others, "harness: the viewing has a second home"
    return others[0]


def test_gate2_same_home_tag_keeps_the_question(app, rw):
    a = Asked(app, rw)
    tag = _same_home_tag(a)
    assert tag, "harness: the verdict screen of this home has tag buttons"
    a.r.tap(tag)
    a.press(a.save)
    assert a.notes(rw) == [REQUEST_LIKE], ("a same-home tag (keeps the note wait, RUIFIX9) dropped the question",
                                           a.notes(rw))


@pytest.mark.parametrize("which", ["save", "new"])
def test_gate2_other_home_tag_drops_the_question(app, rw, which):
    from test_rf11_note_or_request_expiry import _dead
    a = Asked(app, rw)
    tag = _same_home_tag(a)
    assert tag, "harness: the verdict screen of this home has tag buttons"
    other = "rb:dt:" + a.rid[3:] + ":" + _other_home(app, a) + ":" + tag.rsplit(":", 1)[1]
    a.r.tap(other)
    _dead(a, rw, getattr(a, which), f"tag of another home then '{which}'")
