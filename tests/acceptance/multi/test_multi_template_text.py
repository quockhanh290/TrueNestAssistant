"""MULTI acceptance tests, approved Vietnamese template wording (owner 23/10).

The owner approved the three Vietnamese templates of
docs/design/multi-send-2026-10-23.md section 4 on 23/10, with every pronoun
(including the closing line of Mẫu chào, formerly a hard-coded Anh/chị) taken
from the broker's saved pronoun through the shared pronoun rule
(utils.get_pronoun). The fixed lines are pinned here; the listing lines are
derived from the Mẫu chào output of the same run (the SENDLINK brief).
Spec item O6 of _spec_multi.md.
ACCEPTANCE FILE (R21): Codex must not edit this file.
"""
import re

import pytest
import db

from mt_harness import TEMPLATES, Harness, LIST_LINE


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _both(h, pronoun, uid, key):
    """(bot text, web text) for client Lan, 2 listings, vi, template key; links normalised."""
    me = h.broker(uid, pronoun=pronoun)
    ids = h.listings(me, 2, "TXT")
    cid = h.client(me, "Lan")
    h.compose(me, cid, ids, "vi")
    bot_msg, _ = h.bot_template_copy(me, key)
    status, body = h.web_send(me, cid, ids, lang="vi", template=key)
    assert status == 200, f"web send: {status} {body!r}"
    return h.normalize(bot_msg or ""), h.normalize(body.get("message") or "")


def _lines(text):
    return [l for l in (text or "").splitlines() if l.strip()]


def _cap(p):
    return p[:1].upper() + p[1:]


FIRST = {
    "greet": "Chào Lan! Em có 2 căn phù hợp với nhu cầu của anh/chị đây ạ:",
    "short": "Chào Lan, em gửi anh/chị 2 căn nhé:",
    "viewing": "Chào Lan! Em gửi lại anh/chị 2 căn mình đã trao đổi:",
}
LAST = {
    "greet": "Anh/chị ưng căn nào để em sắp xếp đi xem ạ? 😊",
    "short": "Anh/chị xem rồi nhắn em nha!",
    "viewing": "Anh/chị muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅",
}
# LINKLINE (owner 21/11): every link sits alone on its own line, the label on the
# line just above it (Telegram on phones cut "...chi tiết: https://..." into "t:%20https://...").
# Pairs are (label line, link line).
LINKS = {
    "greet": [("🔗 Xem ảnh và chi tiết:", "<LINK>"), ("📊 So sánh 2 căn:", "<LINK>#so-sanh")],
    "short": [("🔗 Ảnh và chi tiết:", "<LINK>")],
    "viewing": [("🔗 Xem ảnh và chi tiết:", "<LINK>"), ("📊 So sánh 2 căn:", "<LINK>#so-sanh")],
}


def _listing_block(text):
    """Lines from the first numbered line to the line before the first link label (or link) line."""
    lines = _lines(text)
    start = next((i for i, l in enumerate(lines) if LIST_LINE.match(l)), None)
    end = next((i for i, l in enumerate(lines)
                if "<LINK>" in l or l.lstrip().startswith(("🔗", "📊"))), None)
    if start is None or end is None or end <= start:
        return []
    return lines[start:end]


@pytest.mark.parametrize("pronoun", ["chị", "anh"])
@pytest.mark.parametrize("key", TEMPLATES)
def test_approved_wording(h, key, pronoun):
    uid = 7701 if pronoun == "chị" else 7702
    bot, web = _both(h, pronoun, uid, key)
    assert bot and bot == web, f"[{key}/{pronoun}] bot and web differ:\n{bot!r}\nvs\n{web!r}"
    lines = _lines(web)
    assert lines and lines[0] == FIRST[key], \
        f"[{key}/{pronoun}] first line {lines[:1]!r}, want {FIRST[key]!r}"
    assert lines[-1] == LAST[key], \
        f"[{key}/{pronoun}] closing line {lines[-1]!r}, want {LAST[key]!r}"
    links = [(lines[i - 1] if i else "", l) for i, l in enumerate(lines) if "<LINK>" in l]
    assert links == LINKS[key], \
        f"[{key}/{pronoun}] (label line, link line) pairs {links}, want {LINKS[key]}"
    assert [int(LIST_LINE.match(l).group(1)) for l in lines if LIST_LINE.match(l)] == [1, 2], \
        f"[{key}/{pronoun}] listings must be numbered 1 and 2"


def test_listing_lines_follow_greet(h):
    me = h.broker(7711, pronoun="chị")
    ids = h.listings(me, 2, "TXT")
    cid = h.client(me, "Lan")
    out = {}
    for key in TEMPLATES:
        status, body = h.web_send(me, cid, ids, lang="vi", template=key)
        assert status == 200, f"[{key}] {status} {body!r}"
        out[key] = h.normalize(body.get("message") or "")
    greet = _listing_block(out["greet"])
    assert greet, f"Mẫu chào has no listing block: {out['greet']!r}"
    assert _listing_block(out["viewing"]) == greet, "Mẫu nhắc xem nhà must list listings like Mẫu chào"
    want_short = [re.sub(r"^(\d+\. )🏠 ", r"\1", l) for l in greet if LIST_LINE.match(l)]
    assert _listing_block(out["short"]) == want_short, \
        f"Mẫu ngắn lines {_listing_block(out['short'])} want {want_short}"


@pytest.mark.parametrize("key", TEMPLATES)
def test_no_anh_for_chi(h, key):
    me = h.broker(7721, pronoun="chị")
    ids = h.listings(me, 2, "TXT")
    cid = h.client(me, "Lan")
    db.update_client(cid, broker_id=me, gender="female")
    h.compose(me, cid, ids, "vi")
    bot_msg, _ = h.bot_template_copy(me, key)
    status, body = h.web_send(me, cid, ids, lang="vi", template=key)
    assert status == 200, f"web send: {status} {body!r}"
    bot, web = h.normalize(bot_msg or ""), h.normalize(body.get("message") or "")
    for side, text in (("bot", bot), ("web", web)):
        assert text, f"[{key}] {side} gave no message"
        assert "Anh/chị" not in text and "anh/chị" not in text, f"[{key}] {side} has Anh/chị: {text!r}"
        assert not re.search(r"(?<![\w])anh(?![\w])", text, flags=re.IGNORECASE), \
            f"[{key}] {side} says anh to a chị broker: {text!r}"
