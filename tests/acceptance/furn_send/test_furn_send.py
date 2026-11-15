"""FURN-SEND acceptance (gate round 0, rule G1 / G9).

Spec: _spec_furn_send.md at the worktree root.
Owner decision 23/10 (memory project-regen-decisions-23-10, update after
REGEN-A 76c7322): the client send message says the furnishing with the same
words as the post: "nội thất đầy đủ / nội thất cơ bản / nội thất trống" in
Vietnamese, and the post words in the other four languages, from ONE table.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Tests marked FURN-SEND were strict xfail (marks removed at the round 1
gate, all pass on the lane): each failed with an
AssertionError under --runxfail (measured on main d6936a2) and passes on the
reference change described in _spec_furn_send.md section 6. Tests marked
GUARD pass on main and must stay green (they pin what must not change).

Real paths (rule R7): the bot copy button and POST /api/share go through the
SENDLINK harness (tests/acceptance/send_share_link/sl_harness.py: bot.on_callback
with fake Telegram objects, the real webapp/server.py on 127.0.0.1, a fresh
temporary SQLite file per test, never broker_bot.db). The domain tests call
db.send_message.build_client_message, the one composer both sides call
(db/send_message.py:134) and post_template.build_post, the one post
assembler (post_template.py:94).
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SL = os.path.join(os.path.dirname(_HERE), "send_share_link")
if _SL not in sys.path:
    sys.path.insert(0, _SL)

from sl_harness import Harness  # noqa: E402

from listings import post_template  # noqa: E402
from db import send_message  # noqa: E402

LANGS = ("vi", "en", "ko", "zh", "ru")      # db/send_message.py:4
CODES = ("full", "basic", "empty")          # schema.py:52 FURNISHING_VALUES
# Vietnamese post words, owner 23/10; pinned on the post side by
# tests/acceptance/regen/test_regen_template.py:223-225.
VI_POST = {"full": "nội thất đầy đủ", "basic": "nội thất cơ bản",
           "empty": "nội thất trống"}
# Every other Vietnamese furnishing wording measured on main d6936a2 in a
# client-facing or post text (db/send_message.py:17 and :96,
# feat_write.py:22). None may reach the client message any more.
VI_OLD = ("full nội thất", "nhà trống", "Full", "Đầy đủ", "Không nội thất")

A = 82601


def _parsed(code, **extra):
    p = {"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
         "building_name": "FTOA", "area_m2": 60.0, "furnishing": code,
         "property_type": "apartment"}
    p.update(extra)
    return p


def _post_word(code, lang):
    """The furnishing words the post shows for this code and language.

    post_template.py:159 takes the word from LANG_TABLES[lang]["furnishing"]
    (post_template.py:17-21) through lab(), which lower-cases Vietnamese
    (post_template.py:108). The word is checked against the real post text
    so the expectation is what a broker really sees in the post."""
    word = post_template.LANG_TABLES[lang]["furnishing"][code]
    if lang == "vi":
        word = word.lower()
    post = post_template.build_post(_parsed(code), lang)
    assert word in post, (lang, code, word, post)
    return word


def _furn_segments(msg):
    """Furnishing part of each listing's detail line in a client message.

    db/send_message.py:91-98 (vi) and :112-119 (other languages) write the
    detail line as '   📐 <area>m², <furnishing>'."""
    out = []
    for line in (msg or "").splitlines():
        if "📐" in line and "m², " in line:
            out.append(line.split("m², ", 1)[1].strip())
    return out


def _message(code, lang):
    return send_message.build_client_message(
        {"name": "Lan"}, [{"parsed": _parsed(code)}], "chị", lang)


# ----------------------------------------------- 1. same words as the post
def test_vietnamese_send_message_uses_the_post_words():
    for code in CODES:
        msg = _message(code, "vi")
        segs = _furn_segments(msg)
        assert segs == [_post_word(code, "vi")], (code, segs, msg)
        assert segs == [VI_POST[code]], (code, segs)
        for old in VI_OLD:
            assert old not in msg, (code, old, msg)


@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_guard_other_languages_keep_the_post_words(lang):
    """GUARD: on main the four other languages already match the post
    (measured: 12 of 12 code/language pairs equal); they must stay so."""
    for code in CODES:
        msg = _message(code, lang)
        assert _furn_segments(msg) == [_post_word(code, lang)], (lang, code, msg)
        assert code not in _furn_segments(msg), (lang, code, msg)


# --------------------------------------------------------- 2. one table only
@pytest.mark.parametrize("lang", LANGS)
def test_one_table_changes_post_and_send_message_together(monkeypatch, lang):
    # Coordinator ruling 24/10 (G2): since LABELS-KZR 03b3c84 the ko, zh and
    # ru posts take their words from the shared code table
    # (listing_codes.CODE_TABLE through code_label in post_template.build_post
    # lab()), while vi and en still read LANG_TABLES. The "one table" is the
    # source the post really reads, so the sentinel goes there per language.
    sentinel = f"zz-{lang}-furnword"
    if lang in ("vi", "en"):
        monkeypatch.setitem(post_template.LANG_TABLES[lang]["furnishing"],
                            "full", sentinel)
    else:
        from listings import listing_codes
        monkeypatch.setitem(listing_codes.CODE_TABLE["furnishing"]["full"],
                            lang, sentinel)
    post = post_template.build_post(_parsed("full"), lang)
    assert sentinel in post, post          # the post really reads this table
    msg = _message("full", lang)
    assert _furn_segments(msg) == [sentinel], msg


def test_writer_and_send_aliases_are_the_post_table():
    from listings import feat_write
    from broker_clients import feat_sendclient
    for lang in LANGS:
        table = post_template.LANG_TABLES[lang]["furnishing"]
        assert send_message.FURN_MAP[lang] is table, lang
        assert feat_sendclient.FURN_MAP[lang] is table, lang
    assert feat_write.FURN_VI is post_template.LANG_TABLES["vi"]["furnishing"]


# ------------------------------------------------ 3. real bot and web paths
@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _three_listings(uid):
    import db
    out = []
    for i, code in enumerate(CODES):
        out.append(db.create_listing(
            uid, status="submitted", photo_file_ids=[f"ph-FS-{i}"],
            raw_text=f"Cho thue can ho toa FSTOA{i}",
            parsed=_parsed(code, building_name=f"FSTOA{i}",
                           price_vnd=9_000_000.0 + i * 500_000),
            missing_fields=[]))
    return out


def test_bot_copied_message_uses_the_post_words(h):
    h.broker(A, pronoun="chị")
    cid = h.client(A, name="Lan")
    lids = _three_listings(A)
    h.compose(A, cid, lids, "vi")
    msg = h.copy(A) or ""
    assert h.tokens(msg), "no composed client message: " + msg
    assert _furn_segments(msg) == [VI_POST[c] for c in CODES], msg
    for old in VI_OLD:
        assert old not in msg, (old, msg)


def test_web_message_uses_the_post_words_and_equals_the_bot(h):
    h.broker(A, pronoun="chị")
    cid = h.client(A, name="Lan")
    lids = _three_listings(A)
    status, body = h.web_send(A, cid, lids, "vi", name="Lan")
    assert status == 200, body
    web_msg = body.get("message") or ""
    assert _furn_segments(web_msg) == [VI_POST[c] for c in CODES], web_msg
    h.compose(A, cid, lids, "vi")
    bot_msg = h.copy(A) or ""
    assert _furn_segments(bot_msg) == _furn_segments(web_msg), (bot_msg, web_msg)


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_guard_bot_message_other_languages_unchanged(h, lang):
    """GUARD: bot copy in en/ru keeps the post words (they match on main)."""
    h.broker(A, pronoun="chị")
    cid = h.client(A, name="Lan")
    lids = _three_listings(A)
    h.compose(A, cid, lids, lang)
    msg = h.copy(A) or ""
    assert h.tokens(msg), "no composed client message: " + msg
    assert _furn_segments(msg) == [_post_word(c, lang) for c in CODES], msg


# ------------------- 4. bot listing detail shows a label, not the raw code
# Owner decision 23/10 (spec section 9, Q3: fix in this lane). Measured on
# main, the bot listing detail prints the stored code ("Nội thất: full",
# feat_listings.py:188 and :381). It must show the same value as the bot
# pre-save summary for the same listing (utils.py:723, :788-790).
@pytest.mark.parametrize("cb", ["detail:{lid}:0:s:a", "qdetail:{lid}:0"])
def test_bot_listing_detail_shows_the_summary_label(h, cb):
    import db
    from core import utils
    h.broker(A, pronoun="chị")
    lids = _three_listings(A)
    for lid, code in zip(lids, CODES):
        listing = db.get_listing(lid)
        summary = utils._confirm_summary(listing)
        summary = summary[0] if isinstance(summary, tuple) else summary
        want = [x.split("Nội thất: ", 1)[1].strip()
                for x in str(summary).splitlines() if "Nội thất: " in x]
        assert len(want) == 1, summary
        since = h.tap(A, cb.format(lid=lid))
        shown = [m.get("text") or "" for m in h.to(A, since)]
        assert shown, "no detail message for " + cb
        lines = [x for x in shown[-1].splitlines() if x.startswith("Nội thất: ")]
        assert lines == ["Nội thất: " + want[0]], (code, lines, shown[-1])
        assert code not in lines[0].split(": ", 1)[1], (code, lines)
