"""RUIFIX13 acceptance (Opus round 0, 11/11/2026). Spec: _spec_ruifix13.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
K21: a button carrying someone else's request id must answer exactly like a made-up id, in the TAPPER's language,
without the request code. Real handler (feat_renter.on_callback) through the clientbot Env (temporary SQLite file).
Meaning only (G10): real vs made-up answers compared whole, language checked by script, never exact wording.
"""
import pathlib
import sys

import pytest

_CB = str(pathlib.Path(__file__).resolve().parent.parent / "clientbot")
if _CB not in sys.path:
    sys.path.insert(0, _CB)

from cb_harness import FULL_EN, FULL_VI, env, lang_ok, prod  # noqa: E402,F401

A, B = 881301, 881302
FAKE_TAIL = "f0f0f0f0f0f0"

# (A's text, A's Telegram code, B's own request text or None, B's Telegram code, language B must get)
PAIRS = {
    "A_vi__B_telegram_ko": (FULL_VI, "vi", None, "ko", "ko"),
    "A_en__B_own_vi_request_telegram_ko": (FULL_EN, "en", FULL_VI, "ko", "vi"),
}


def _callbacks(tail):
    rid = "rr:" + tail
    return {
        "close": "rb:close:" + rid,
        "closeyes": "rb:closeyes:" + rid,
        "closeno": "rb:closeno:" + rid,
        "more": "rb:more:" + rid,
        "kp": f"rb:kp:{tail}:k",
        "fp": f"rb:fp:{tail}:h1:d:0:1",
        "fm": f"rb:fm:{tail}:h1:w:0",
        "fc": f"rb:fc:{tail}:h1:y:0",
        "fv": f"rb:fv:{tail}:h1:y:0",
        "dc": f"rb:dc:{tail}:n:lid1",
        "pq": "rb:pq:" + tail,
        "dv": f"rb:dv:{tail}:h1:l",
        "dr": f"rb:dr:{tail}:h1:m",
        "dt": f"rb:dt:{tail}:h1:a",
        "dn": f"rb:dn:{tail}:v1",
        "ds": "rb:ds:" + tail,
        "dx": f"rb:dx:{tail}:h1",
        "dm": f"rb:dm:{tail}:h1",
    }


def _world(env, pair):
    prod("renter.feat_renter")
    a_text, a_code, b_text, b_code, b_lang = PAIRS[pair]
    rid = env.post(A, a_text, a_code)
    if b_text:
        env.post(B, b_text, b_code)
    return rid, b_code, b_lang


def _seen(env, uid, data, code):
    """Everything the tapper sees from one tap: query answers, then sent/edited texts, then button data."""
    out = env.tap(uid, data, code)
    answers = [a.get("text") for a in env.last_answers]
    texts = [e.get("text") for e in out]
    datas = [str(getattr(b, "callback_data", "") or "")
             for e in out for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]
    return answers, texts, datas


def _a_row(env, rid):
    return env.q("SELECT * FROM renter_requests WHERE id=?", rid)


@pytest.mark.parametrize("which", sorted(_callbacks("x")))
@pytest.mark.parametrize("pair", sorted(PAIRS))
def test_other_renters_request_answers_like_a_made_up_one(env, pair, which):
    rid, b_code, b_lang = _world(env, pair)
    tail = rid.split(":", 1)[1]
    real = _seen(env, B, _callbacks(tail)[which], b_code)
    fake = _seen(env, B, _callbacks(FAKE_TAIL)[which], b_code)
    assert real[:2] == fake[:2], (f"{which}: B tells A's real request from a made-up one", real, fake)
    shown = [t for t in real[0] + real[1] if t]
    assert shown, f"{which}: B got no answer at all"
    wrong = [t for t in shown if not lang_ok(t, b_lang)]
    assert not wrong, (f"{which}: answer not in the tapper's language {b_lang}", wrong)
    leaked = [t for t in shown + real[2] if tail in t]
    assert not leaked, (f"{which}: A's request code reached B", leaked)


@pytest.mark.parametrize("pair", sorted(PAIRS))
def test_guard_request_untouched_after_every_tap_of_b(env, pair):
    rid, b_code, _b_lang = _world(env, pair)
    tail = rid.split(":", 1)[1]
    before = _a_row(env, rid)
    for data in _callbacks(tail).values():
        _seen(env, B, data, b_code)
    after = _a_row(env, rid)
    assert after and after[0]["status"] == "open", ("A's request was changed by B", after)
    assert after == before, "A's request row changed after B's taps"


@pytest.mark.parametrize("pair", sorted(PAIRS))
def test_guard_owner_still_sees_the_code(env, pair):
    rid, _b_code, _b_lang = _world(env, pair)
    a_code = PAIRS[pair][1]
    tail = rid.split(":", 1)[1]
    _ans, confirm, _d = _seen(env, A, "rb:close:" + rid, a_code)
    assert any(tail in (t or "") for t in confirm), ("the owner's close confirmation lost the code", confirm)
    _ans, closed, _d = _seen(env, A, "rb:closeyes:" + rid, a_code)
    assert any(tail in (t or "") for t in closed), ("the owner's closed message lost the code", closed)
    assert _a_row(env, rid)[0]["status"] == "closed", "guard: the owner can still close"
