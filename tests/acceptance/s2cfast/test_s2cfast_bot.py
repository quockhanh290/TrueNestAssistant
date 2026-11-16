"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST round 0, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md sections 1 and 3.

Owner decision 11/11 (popup): every tap of the send-to-client flow is answered
exactly once (1); the first send does not show the language picker - stored
client language, else Vietnamese - and the composed message keeps a
"change language" button (3). Supersedes GROUPD Q1 answer A ("unknown
language: ask once") - see spec section 6 for the old tests this replaces.

Groups:
  RED on main  - test_once_*, test_default_*, test_first_answer_error_*,
                 test_answer_runs_alongside_edit_*
  GUARD        - test_guard_* (strict=False: count answers but never raise;
                 green on main and must stay green).
"""
import pytest

from s2c_harness import COMPOSED, PICKER, Harness

A, B = 83101, 83102


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=True)
    harness.broker(A)
    return harness


@pytest.fixture
def g(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=False)
    harness.broker(A)
    return harness


def _once(h, qid):
    got = h.answers_of(qid)
    assert len(got) == 1, [(a["data"], a["text"], a["show_alert"]) for a in got]
    return got[0]


def _datas(buttons):
    return [b.callback_data for b in buttons]


# ------------------------------------------------------------ 1. answered once
def test_once_done_with_stored_language_reaches_composed_message(h):
    lids = h.listings(A, 2)
    cid = h.client(A, language="en")
    h.pick(A, cid, lids)
    cur, qid = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    _once(h, qid)
    text = h.composed(A, cur)
    assert text is not None, [m["text"] for m in h.to(A, cur)]
    assert "English" in text          # feat_sendclient.py:52 label of the language used


def test_once_done_with_nothing_ticked_shows_the_alert_as_the_only_answer(h):
    h.listings(A, 2)
    cid = h.client(A)
    h.tap(A, f"send2client:start:{cid}")
    cur, qid = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    ans = _once(h, qid)
    # feat_sendclient.py:394 "<Pn> tích ít nhất 1 căn nhé!" - the idea: an alert naming 1 listing
    assert ans["show_alert"] and "1 căn" in (ans["text"] or ""), ans
    assert h.composed(A, cur) is None and h.pages(A) == []


def test_once_toggle_over_the_limit_alerts_once_and_keeps_five(h):
    lids = h.listings(A, 6)
    cid = h.client(A)
    h.pick(A, cid, lids[:5])
    cur, qid = h.tap(A, f"send2client:toggle:{lids[5]}")
    assert h.errors == [], h.errors
    ans = _once(h, qid)
    # feat_sendclient.py:368 "Tối đa {max} căn thôi ạ!"; db/settings.py:120 SEND_MAX_LISTINGS=5
    assert ans["show_alert"] and "5" in (ans["text"] or ""), ans
    assert sorted(h.ctx(A).user_data["send2client"]["selected"]) == sorted(lids[:5])


def test_once_toggle_of_a_listing_not_offered_alerts_once(h):
    lids = h.listings(A, 2)
    h.broker(B)
    other = h.listings(B, 1, tag="OT")[0]
    cid = h.client(A)
    h.pick(A, cid, lids[:1])
    cur, qid = h.tap(A, f"send2client:toggle:{other}")
    assert h.errors == [], h.errors
    ans = _once(h, qid)
    assert ans["show_alert"] and ans["text"], ans
    assert h.ctx(A).user_data["send2client"]["selected"] == [lids[0]]


def test_once_tap_on_an_old_done_button_after_sending(h):
    lids = h.listings(A, 1)
    cid = h.client(A)          # no language: the setup taps answer once on main too
    assert h.compose_any(A, cid, lids) is not None
    h.tap(A, "send2client:sent")
    cur, qid = h.tap(A, "send2client:done")      # old message, session gone
    assert h.errors == [], h.errors
    _once(h, qid)


def test_once_every_tap_of_a_full_walk(h):
    """start, 2 ticks, Xong, Đổi ngôn ngữ, ko, Đổi mẫu, Mẫu ngắn, Copy, Đã gửi."""
    lids = h.listings(A, 3)
    cid = h.client(A, language="en")
    taps = [f"send2client:start:{cid}", f"send2client:toggle:{lids[0]}",
            f"send2client:toggle:{lids[1]}", "send2client:done", "send2client:lang:pick",
            "send2client:lang:ko", "send2client:tplmenu", "send2client:tpl:short",
            "send2client:copy", "send2client:sent"]
    qids = [h.tap(A, data)[1] for data in taps]
    assert h.errors == [], h.errors
    counts = {data: len(h.answers_of(q)) for data, q in zip(taps, qids)}
    assert all(n == 1 for n in counts.values()), counts
    row = h.client_row(cid)
    assert sorted(x.get("id") for x in row.get("sent_listings") or []) == sorted(lids[:2])


def test_first_answer_error_does_not_stop_the_screen(h):
    """Telegram may refuse even the first answer (query older than its limit
    after a long queue). The screen must still change (spec 1.3)."""
    lids = h.listings(A, 1)
    cid = h.client(A, language="en")
    h.pick(A, cid, lids)
    h.first_answer_error = True
    cur, qid = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    assert h.composed(A, cur) is not None


# ------------------------------------------------------------ 2a. ack alongside edit
@pytest.mark.parametrize("step", ["start", "toggle", "done", "sent"])
def test_answer_runs_alongside_edit(h, step):
    """Spec 2.1: the answer request and the screen edit are in flight together:
    the edit starts before the answer has finished (answer takes 0.2 s)."""
    lids = h.listings(A, 2)
    cid = h.client(A)          # no language: setup taps answer once on main too
    seq = {"start": [f"send2client:start:{cid}"],
           "toggle": [f"send2client:start:{cid}", f"send2client:toggle:{lids[0]}"],
           "done": [f"send2client:start:{cid}", f"send2client:toggle:{lids[0]}",
                    "send2client:done"],
           "sent": None}[step]
    if step == "sent":
        assert h.compose_any(A, cid, lids[:1]) is not None
        seq = ["send2client:sent"]
    for data in seq[:-1]:
        h.tap(A, data)
    h.answer_delay = 0.2
    cur, qid = h.tap(A, seq[-1])
    assert h.errors == [], h.errors
    ans = _once(h, qid)
    edits = h.edits_of(qid)
    assert edits, "no screen change"
    assert edits[0]["t0"] < ans["t1"], (edits[0]["t0"], ans["t0"], ans["t1"])


# ------------------------------------------------------------ 3. one tap less
@pytest.mark.parametrize("lang,greet", [(None, "vi"), ("en", "en"), ("ko", "ko"), ("vi", "vi")])
def test_default_first_send_has_no_language_picker(h, lang, greet):
    lids = h.listings(A, 2)
    cid = h.client(A, language=lang)
    h.pick(A, cid, lids)
    cur, qid = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    assert not h.picker_shown(A, cur)
    text = h.composed(A, cur)
    assert text is not None, [m["text"] for m in h.to(A, cur)]
    assert h.page_lang(h.token(text)) == greet
    # a way to change the language stays on the composed message (spec 3.2)
    btns = h.last_markup_buttons(A, cur)
    change = [b for b in btns if "ngôn ngữ" in b.text.lower()]
    assert len(change) == 1, [b.text for b in btns]


def test_default_change_language_recomposes_in_the_new_language(h):
    lids = h.listings(A, 1)
    cid = h.client(A)
    h.pick(A, cid, lids)
    cur, _ = h.tap(A, "send2client:done")
    change = [b for b in h.last_markup_buttons(A, cur) if "ngôn ngữ" in b.text.lower()]
    assert len(change) == 1
    cur, _ = h.tap(A, change[0].callback_data)
    assert h.picker_shown(A, cur)
    codes = [d for d in _datas(h.last_markup_buttons(A, cur))
             if d.startswith("send2client:lang:") and d != "send2client:lang:pick"]
    assert sorted(codes) == sorted(f"send2client:lang:{c}" for c in ("vi", "en", "ko", "zh", "ru"))
    cur, _ = h.tap(A, "send2client:lang:en")
    text = h.composed(A, cur)
    assert text is not None and h.page_lang(h.token(text)) == "en"
    assert h.errors == [], h.errors


def test_default_tap_count_from_client_card_to_saved_is_five(h):
    """start, tick, tick, Xong, Đã gửi = 5 taps; the client row records the send."""
    lids = h.listings(A, 2)
    cid = h.client(A)
    taps = [f"send2client:start:{cid}", f"send2client:toggle:{lids[0]}",
            f"send2client:toggle:{lids[1]}", "send2client:done"]
    for data in taps:
        h.tap(A, data)
    assert "send2client:sent" in _datas(h.last_markup_buttons(A))
    h.tap(A, "send2client:sent")
    row = h.client_row(cid)
    assert sorted(x.get("id") for x in row.get("sent_listings") or []) == sorted(lids)
    assert h.errors == [], h.errors


def test_default_listing_deleted_before_done_reopens_the_picker_without_it(h):
    """SENDLINK rule (test_send_share_link_bot.py:323) moved to the new first
    compose tap: Xong itself reopens the picker without the deleted listing."""
    import db
    lids = h.listings(A, 2)
    cid = h.client(A)
    h.pick(A, cid, lids)
    db.set_listing_status(lids[1], "deleted")
    cur, _ = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    assert h.composed(A, cur) is None
    toggles = [d for d in _datas(h.last_markup_buttons(A, cur)) if d and d.startswith("send2client:toggle:")]
    assert f"send2client:toggle:{lids[0]}" in toggles and f"send2client:toggle:{lids[1]}" not in toggles, toggles
    assert all(lids[1] not in p["listing_ids"] for p in h.pages(A))


def test_default_cancelled_client_before_done_gets_refusal_and_no_page(h):
    """SENDLINK gate r1 rule (test_send_share_link_gate_r1.py:155) moved to Xong."""
    import db
    from db import client_rules
    lids = h.listings(A, 2)
    cid = h.client(A)
    h.pick(A, cid, lids)
    db.update_client(cid, broker_id=A, status="cancelled")
    cur, _ = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    assert h.pages(A) == []
    shown = " | ".join(m["text"] or "" for m in h.to(A, cur))
    assert client_rules.CLIENT_CANCELLED_REFUSAL_TEXT in shown, shown


# ------------------------------------------------------------ guards (green on main)
def test_guard_several_listings_all_in_the_message_and_recorded(g):
    lids = g.listings(A, 3)
    cid = g.client(A, language="vi")
    text = g.compose_any(A, cid, lids)
    assert text is not None
    for i in range(3):
        assert f"SCTOA{i}" in text, text
    g.tap(A, "send2client:sent")
    row = g.client_row(cid)
    assert sorted(x.get("id") for x in row.get("sent_listings") or []) == sorted(lids)


def test_guard_client_without_language_gets_vietnamese(g):
    lids = g.listings(A, 1)
    cid = g.client(A, language=None)
    text = g.compose_any(A, cid, lids, picker_lang="vi")
    assert text is not None and g.page_lang(g.token(text)) == "vi"
    assert "Tiếng Việt" in text


def test_guard_english_client_gets_english(g):
    lids = g.listings(A, 1)
    cid = g.client(A, language="en")
    text = g.compose_any(A, cid, lids, picker_lang="en")
    assert text is not None and g.page_lang(g.token(text)) == "en"
    assert text.startswith("Hi"), text[:40]


def test_guard_zero_ticked_warns_and_composes_nothing(g):
    g.listings(A, 2)
    cid = g.client(A)
    g.tap(A, f"send2client:start:{cid}")
    cur, qid = g.tap(A, "send2client:done")
    alerts = [a for a in g.answers_of(qid) if a["show_alert"]]
    assert len(alerts) == 1 and "1 căn" in alerts[0]["text"]
    assert g.composed(A, cur) is None and g.pages(A) == []


def test_guard_change_language_saves_it_on_the_client(g):
    """Khanh 11/11 (spec 8.2 + 8.5): the changed language is saved on the
    client; the common moment is the send (Đã gửi), so check after it."""
    lids = g.listings(A, 1)
    cid = g.client(A, language="en")
    g.compose_any(A, cid, lids, picker_lang="en")
    g.tap(A, "send2client:lang:pick")
    cur, _ = g.tap(A, "send2client:lang:ko")
    text = g.composed(A, cur)
    assert text is not None and g.page_lang(g.token(text)) == "ko"
    g.tap(A, "send2client:sent")
    assert g.client_row(cid).get("language") == "ko"


def test_guard_other_brokers_session_is_not_used(g):
    lids = g.listings(A, 1)
    cid = g.client(A)
    g.pick(A, cid, lids)
    g.broker(B)
    cur, _ = g.tap(B, "send2client:done")
    assert g.composed(B, cur) is None
    assert g.pages(B) == [] and g.pages(A) == []
