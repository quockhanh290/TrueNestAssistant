"""ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

S12 keep/drop buttons (Khanh OK 23/11, way 1). Since KHO K3b (2eb46f72, 18/11) on_callback sends EVERY rb:kp: to
_kho_callback, so "Keep my list" / "Drop it" (rb:kp:<tail>:k|d) answer "This home is no longer available" and never
reach renter_kept.answer. Rule: only rb:kp:<k_ code matching KHO_START_RE> goes to the kho branch.
Driven through the real on_callback, as the bot receives the tap.
"""
from kho_a1_harness import UID, Chat, code_of, no_ops_send, pair, prod, rw  # noqa: F401


def _ended_request(rw):
    rid = rw.request(tg=UID, lang="en", bridge=False)
    rw.bind()
    assert prod("renter.renter_rules").close_request_for(UID, rid, rw.clock.t) == "closed", "fixture: request ended"
    return rid


def _buttons(rid):
    _body, markup = prod("renter.feat_renter").keep_ask_content(rid, "en")
    keep, drop = (b.callback_data for b in markup.inline_keyboard[0])
    assert keep.endswith(":k") and drop.endswith(":d") and keep.startswith("rb:kp:"), (keep, drop)
    return keep, drop


def _tap_and_spy(rw, monkeypatch, data):
    kept = prod("renter.renter_kept")
    calls, real = [], kept.answer
    monkeypatch.setattr(kept, "answer", lambda *a, **k: (calls.append((a, k)), real(*a, **k))[1])
    chat = Chat(rw)
    chat.tap(data)
    return chat, calls


def _choice(rw, rid):
    return rw.q("SELECT keep_choice FROM renter_requests WHERE id=?", rid)[0]["keep_choice"]


def test_s12_keep_button_reaches_renter_kept_answer(rw, monkeypatch):
    rid = _ended_request(rw)
    keep, _drop = _buttons(rid)
    chat, calls = _tap_and_spy(rw, monkeypatch, keep)
    gone = prod("renter.renter_text").get("khostart_gone", "en")
    assert gone not in chat.texts(), "the keep tap was eaten by the /kho branch"
    assert [c[0][:3] for c in calls] == [(UID, rid, "keep")], calls
    assert _choice(rw, rid) == "keep"


def test_s12_drop_button_reaches_renter_kept_answer(rw, monkeypatch):
    rid = _ended_request(rw)
    _keep, drop = _buttons(rid)
    chat, calls = _tap_and_spy(rw, monkeypatch, drop)
    assert prod("renter.renter_text").get("khostart_gone", "en") not in chat.texts()
    assert [c[0][:3] for c in calls] == [(UID, rid, "drop")], calls
    assert _choice(rw, rid) == "drop"


def test_kho_attach_code_still_goes_to_the_kho_branch(rw, monkeypatch):
    """Regression guard: rb:kp:k_<valid code> keeps going to the kho attach branch, renter_kept is not called.
    UX bot khách 1.2 (gate 24/11, coordinator approved): the attach builds the kho draft; the pin waits for Post."""
    dear, _cheap = pair(rw)
    rid = rw.request(tg=UID, lang="en", bridge=False)
    chat, calls = _tap_and_spy(rw, monkeypatch, "rb:kp:" + code_of(dear))
    assert calls == []
    draft = prod("db.renter").get_draft(UID)
    assert draft and draft["step"] == "kho_when" and draft["parsed_fields"].get("kho_attach") == rid, \
        "the kho attach draft is built for the open request"
    assert prod("renter.renter_text").get("khostart_gone", "en") not in chat.texts()
