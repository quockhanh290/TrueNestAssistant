"""SENDLINK acceptance tests, bot side (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here; make these pass in product code, then the gate
removes the xfail marks.

Owner decisions 21/10 (docs/design/send-share-link-2026-10-21.md, last section):
  D1 one /s/ link after the listing list, before the closing question;
     from 2 listings one more line that opens the comparison;
  D2 the /s/ page is created when the message is composed, reused within the
     same compose session, and a later send makes a new page;
  D3 public address missing or not https: still send, without a link, tell the
     admin; never a localhost link;
  D4 the single-listing send from the client screen goes through the common
     send flow.
Owner answers 23/10 (relayed by the coordinator):
  Q3 no broker phone in any client message; the broker contact shows only on
     the /s/ page;
  Q6 a listing deleted during the session: refuse and reopen the picker;
  Q7 a page that died during the session: make a new page, recompose with the
     new link, tell the broker in one line.
Coordinator defaults 23/10: Q1 labels as proposed, pinned per language;
  Q2 store share_pages.lang now; Q9 abandoned pages stay in the share list.
"""
import pytest

from sl_harness import (BROKER_PHONE, COMPARE_FRAGMENT, HTTPS_BASE, LANGS,
                        OWNER_PHONE, TTL, Harness, clean_lines, label_problems,
                        layout)


def xfail(why):
    return pytest.mark.xfail(strict=True, raises=AssertionError,
                             reason="SENDLINK: " + why)


A, B = 81501, 81502


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _assert_one_link_layout(h, msg, n):
    """D1 + spec 3.1 rules 1-3 + Q3 on one composed client message."""
    assert isinstance(msg, str) and msg, "no client message was produced"
    lay = layout(msg, h.link_re())
    assert lay["numbers"] == list(range(1, n + 1)), \
        f"expected {n} numbered listings, got {lay['numbers']}"
    tokens = set(h.tokens(msg))
    assert len(tokens) == 1, f"expected exactly one /s/ token in the message, got {tokens}"
    assert len(lay["main"]) == 1, f"expected one main link line, got {len(lay['main'])}"
    assert lay["main"][0] > lay["last_block"], "link is not after the listing list"
    assert lay["main"][0] < lay["closing"], "link is not before the closing question"
    assert not h.link_re().search(lay["lines"][lay["closing"]]), \
        "the closing question line carries a link"
    if n == 1:
        assert lay["compare"] == [] and COMPARE_FRAGMENT not in msg, \
            "a one-listing message has a comparison line"
    else:
        assert len(lay["compare"]) == 1, \
            f"{n} listings need exactly one comparison line, got {len(lay['compare'])}"
        assert lay["last_block"] < lay["compare"][0] < lay["closing"], \
            "comparison line is not between the list and the closing question"
    assert "localhost" not in msg and "127.0.0.1" not in msg
    assert OWNER_PHONE not in msg, "the listing owner's phone reached the client message"
    assert BROKER_PHONE not in msg, "the broker's phone is in the client message (Q3 23/10)"
    return tokens.pop()


def _client_message(h, uid, since):
    """The plain client message among what the bot sent since cursor."""
    sent = [m["text"] for m in h.to(uid, since)
            if m["kind"] == "send" and layout(m["text"], h.link_re())["numbers"]]
    return sent[-1] if sent else None


# ---------------------------------------------------------------- T1 / T2 / T4
@pytest.mark.parametrize("n", (1, 2, 3, 4))
@pytest.mark.parametrize("lang", LANGS)
def test_bot_message_has_one_link_in_the_decided_place(h, lang, n):
    assert len(LANGS) == 5          # T16: the loop is not empty
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, n)
    h.compose(A, cid, lids, lang)
    msg = h.copy(A)
    _assert_one_link_layout(h, msg, n)


@pytest.mark.parametrize("n", (1, 3))
@pytest.mark.parametrize("lang", LANGS)
def test_bot_link_labels_are_in_the_message_language(h, lang, n):
    h.broker(A)
    cid = h.client(A)
    h.compose(A, cid, h.listings(A, n), lang)
    msg = h.copy(A) or ""
    token = _assert_one_link_layout(h, msg, n)
    url = f"{HTTPS_BASE}/s/{token}"
    lay = layout(msg, h.link_re())
    # 1f2bffd4 (LINKLINE, 21/11): the label sits on its own line and the URL alone on the line below, so the label
    # is read from the line above the link line and put back in front of the URL before it is judged.
    def label_and_link(i):
        assert i > 0 and lay["lines"][i - 1].strip(), "the link has no label line above it"
        return lay["lines"][i - 1].strip() + " " + lay["lines"][i].strip()

    problems = label_problems(lang, label_and_link(lay["main"][0]), url, n)
    if n >= 2:
        problems += label_problems(lang, label_and_link(lay["compare"][0]), url, n, compare=True)
    assert not problems, problems


def test_bot_page_is_created_at_compose_with_the_chosen_set(h):
    from webapp import share as public_share
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 3)
    chosen = [lids[0], lids[2]]
    h.compose(A, cid, chosen, "vi")
    msg = h.copy(A)
    tokens = h.tokens(msg or "")
    assert tokens, "the composed message has no /s/ link"
    page = h.page_any(tokens[0])
    assert page is not None, "the token in the message is not in share_pages"
    assert page["broker_id"] == A and page["client_id"] == cid
    assert sorted(page["listing_ids"]) == sorted(chosen)
    assert page["expires_at"] - page["created_at"] == TTL
    assert page.get("lang") == "vi"
    assert h.live(tokens[0])
    html, code = public_share.render_share_page(tokens[0])
    assert code == 200 and BROKER_PHONE in html, "broker contact missing on /s/"
    # composing is not sending: the client is untouched until 'Đã gửi'
    # (spec 3.4: the bot records the send when the broker taps Đã gửi).
    assert h.client_row(cid).get("status") == "new"
    assert h.sent_ids(cid) == []
    since = h.tap(A, "send2client:sent")
    confirm = "\n".join(h.texts(A, since))
    assert h.tokens(confirm) == [tokens[0]], \
        "the 'Đã gửi' confirmation shows a different link than the message"
    assert len(h.pages(A)) == 1, "'Đã gửi' created a second page"
    assert sorted(h.sent_ids(cid)) == sorted(chosen)


def test_bot_comparison_line_points_to_a_page_with_the_comparison_view(h):
    from webapp import share as public_share
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    h.compose(A, cid, lids, "vi")
    msg = h.copy(A) or ""
    cmp_lines = [l for l in msg.splitlines() if COMPARE_FRAGMENT in l]
    assert len(cmp_lines) == 1, "no comparison line in a 2-listing message"
    token = h.tokens(cmp_lines[0])[0]
    assert cmp_lines[0].count(f"{HTTPS_BASE}/s/{token}{COMPARE_FRAGMENT}") == 1
    html, code = public_share.render_share_page(token)
    assert code == 200 and 'id="v-so-sanh"' in html   # webapp/share.py:948


# ---------------------------------------------------------------- T3 / D4
def test_bot_single_listing_send_uses_the_common_flow_with_link(h):
    h.broker(A)
    cid = h.client(A)
    lid = h.listings(A, 1)[0]
    reached = h.drive_single(A, cid, lid, "vi")
    assert reached, "client:send did not lead to the common compose screen (no Copy button)"
    assert h.client_row(cid).get("status") == "new", \
        "the single-listing path still records the send before 'Đã gửi'"
    msg = h.copy(A)
    token = _assert_one_link_layout(h, msg, 1)
    assert h.page_any(token)["listing_ids"] == [lid]
    h.tap(A, "send2client:sent")
    assert h.client_row(cid).get("status") == "sent"
    assert h.sent_ids(cid) == [lid]
    assert len(h.pages(A)) == 1


# ---------------------------------------------------------------- T8 / T9
def test_bot_language_switch_reuses_the_token(h):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    seen = []
    h.compose(A, cid, lids, "vi")
    seen.append(h.tokens(h.copy(A) or ""))
    for lang in ("en", "ko"):
        h.tap(A, "send2client:done")
        h.tap(A, f"send2client:lang:{lang}")
        seen.append(h.tokens(h.copy(A) or ""))
    assert all(seen), f"a language had no link: {seen}"
    assert len({t for ts in seen for t in ts}) == 1, f"token changed between languages: {seen}"
    assert len(h.pages(A)) == 1, "switching language created another page"
    assert h.page_lang(seen[0][0]) == "ko"


def test_bot_reselect_makes_a_new_page_for_the_new_set(h):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 4)
    h.compose(A, cid, lids[:2], "vi")
    first = h.tokens(h.copy(A) or "")
    h.tap(A, f"send2client:start:{cid}")       # "⬅️ Chọn lại" (feat_sendclient.py:525)
    h.tap(A, f"send2client:toggle:{lids[2]}")
    h.tap(A, f"send2client:toggle:{lids[3]}")
    h.tap(A, "send2client:done")
    h.tap(A, "send2client:lang:vi")
    msg = h.copy(A) or ""
    second = h.tokens(msg)
    assert first and second, "a composed message had no link"
    assert set(second) != set(first), "the new set reused the old set's token"
    assert sorted(h.page_any(second[0])["listing_ids"]) == sorted(lids[2:])
    assert "SLTOA0" not in msg and "SLTOA1" not in msg
    h.tap(A, "send2client:sent")
    assert sorted(h.sent_ids(cid)) == sorted(lids[2:])


# ---------------------------------------------------------------- T10 / T11
def test_bot_double_sent_tap_makes_one_page(h):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    h.compose(A, cid, lids, "vi")
    token = h.tokens(h.copy(A) or "")
    assert token, "the composed message has no link"
    h.tap(A, "send2client:sent")
    h.tap(A, "send2client:sent")
    pages = h.pages(A)
    assert [p["token"] for p in pages] == [token[0]]
    ids = h.sent_ids(cid)
    assert sorted(ids) == sorted(lids) and len(ids) == len(set(ids))


def test_bot_second_send_gets_a_new_page(h):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    tokens = []
    for _ in range(2):
        h.compose(A, cid, lids, "vi")
        tokens.append(h.tokens(h.copy(A) or ""))
        h.tap(A, "send2client:sent")
    assert all(tokens), f"a send had no link: {tokens}"
    assert tokens[0][0] != tokens[1][0], "the second send reused the first page"
    assert len(h.pages(A)) == 2
    assert h.live(tokens[0][0]) and h.live(tokens[1][0])


def test_bot_abandoned_compose_page_stays_in_the_share_list(h):
    h.broker(A)
    cid = h.client(A)
    h.compose(A, cid, h.listings(A, 2), "vi")
    token = h.tokens(h.copy(A) or "")
    assert token, "the composed message has no link"
    status, body = h.web("GET", "/api/shares", None, A)
    assert status == 200
    assert [s["token"] for s in body["shares"]] == [token[0]]


# ---------------------------------------------------------------- T12 / Q7
@pytest.mark.parametrize("how", ("cancelled", "expired"))
def test_bot_copy_after_page_died_recomposes_with_a_new_page(h, how):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    lang_since = h.compose(A, cid, lids, "vi")
    preview_lines = set(h.lines_since(A, lang_since))
    old = h.tokens(h.copy(A) or "")
    assert old, "the composed message has no link"
    if how == "cancelled":
        status, body = h.web("POST", f"/api/share/{old[0]}/cancel", {}, A)
        assert (status, body) == (200, {"cancelled": True})
    else:
        h.move_clock(TTL + 3600)
    assert not h.live(old[0])
    since = h.tap(A, "send2client:copy")
    for text in h.texts(A, since):
        dead = [t for t in h.tokens(text) if not h.live(t)]
        assert not dead, f"Copy handed out a dead link: {dead}"
    msg = _client_message(h, A, since)
    new = _assert_one_link_layout(h, msg, 2)
    assert new != old[0] and h.live(new)
    assert sorted(h.page_any(new)["listing_ids"]) == sorted(lids)
    assert len(h.pages(A)) == 2
    extra = [l for l in h.lines_since(A, since, exclude_texts=(msg,))
             if l not in preview_lines and l not in clean_lines(msg)]
    assert len(set(extra)) == 1, f"expected one notice line for the broker, got {extra}"
    since = h.tap(A, "send2client:sent")
    assert h.tokens("\n".join(h.texts(A, since))) == [new]
    assert sorted(h.sent_ids(cid)) == sorted(lids)


# ---------------------------------------------------------------- T13 / T14
def test_bot_html_name_does_not_break_the_link(h):
    h.broker(A)
    name = "Lan <3 & Co"
    cid = h.client(A, name=name)
    lids = h.listings(A, 2)
    since = h.compose(A, cid, lids, "vi")
    shown = "\n".join(t for t in h.texts(A, since))
    msg = h.copy(A) or ""
    assert name in msg and "&lt;" not in msg and "&amp;" not in msg
    token = _assert_one_link_layout(h, msg, 2)
    assert f"{HTTPS_BASE}/s/{token}" in shown, "the HTML preview lost or mangled the link"


@pytest.mark.parametrize("code", ("xx", "fr"))
def test_bot_unknown_language_falls_back_to_vi_with_link(h, code):
    h.broker(A)
    lids = h.listings(A, 2)
    c1, c2 = h.client(A), h.client(A)
    h.compose(A, c1, lids, "vi")
    vi = h.copy(A) or ""
    h.compose(A, c2, lids, code)
    other = h.copy(A) or ""
    token = _assert_one_link_layout(h, other, 2)
    assert h.normalize(other) == h.normalize(vi)
    assert h.page_lang(token) == "vi"


# ---------------------------------------------------------------- Q6 deleted listing
def _picker_reopened(h, uid, since, alive, deleted):
    btns = h.last_buttons(uid, since)
    return (f"send2client:toggle:{alive}" in btns
            and f"send2client:toggle:{deleted}" not in btns
            and "send2client:copy" not in btns)


def test_bot_listing_deleted_before_compose_reopens_the_picker(h):
    import db
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    h.tap(A, f"send2client:start:{cid}")
    for lid in lids:
        h.tap(A, f"send2client:toggle:{lid}")
    db.set_listing_status(lids[1], "deleted")
    # S2CFAST 11/11: the check moved from the language tap to the Done tap.
    since = h.tap(A, "send2client:done")
    shown = "\n".join(h.texts(A, since))
    assert "SLTOA1" not in shown, "the deleted listing is in what the broker sees"
    assert _picker_reopened(h, A, since, lids[0], lids[1]), \
        "the picker was not reopened without the deleted listing"
    assert all(lids[1] not in p["listing_ids"] for p in h.pages(A)), \
        "a /s/ page contains the deleted listing"
    # From the reopened picker the broker sends the remaining listing.
    since = h.tap(A, "send2client:done")
    if "send2client:sent" not in h.last_buttons(A, since):
        h.tap(A, f"send2client:toggle:{lids[0]}")
        h.tap(A, "send2client:done")
    token = _assert_one_link_layout(h, h.copy(A), 1)
    assert h.page_any(token)["listing_ids"] == [lids[0]]


def test_bot_listing_deleted_before_sent_reopens_the_picker(h):
    import db
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    h.compose(A, cid, lids, "vi")
    assert h.tokens(h.copy(A) or ""), "the composed message has no link"
    db.set_listing_status(lids[1], "deleted")
    since = h.tap(A, "send2client:sent")
    assert h.client_row(cid).get("status") == "new" and h.sent_ids(cid) == []
    assert _picker_reopened(h, A, since, lids[0], lids[1]), \
        "the picker was not reopened without the deleted listing"


# ---------------------------------------------------------------- foreign broker
def test_bot_other_broker_cannot_send_for_my_client(h):
    h.broker(A)
    h.broker(B)
    cid = h.client(A)
    lids = h.listings(A, 2)
    h.compose(A, cid, lids, "vi")
    mine = h.tokens(h.copy(A) or "")
    assert mine, "the owner's composed message has no link"
    h.compose(B, cid, lids, "vi")
    msg = h.copy(B)
    assert not msg, "broker B got a client message for broker A's client"
    assert h.pages(B) == []
    assert len(h.pages(A)) == 1
