"""TRANSFIX2 acceptance (Opus round 0, 12/11/2026). Rule R21: Sonnet/Codex must not edit this file.

Spec: .coord/_spec_transfix2.md. Root cause (TrueNestAssistant/.coord/slang/d21c-remeasure-2026-11-12.md, re-measure
on main 3c8538c, real AI): 6 of the 8 unsaved translations were listing tg:e6d28179b59c, which has 4 highlights
appended right after the hashtag line. The AI added or dropped a BLANK line; translate._anthropic checks only
non-empty lines (db/post_lang.shape_ok) so the answer passed, then translate_listing compared the TOTAL line count
(blank lines included, translate.py:606), dropped the answer silently after ONE call and locked the pair for 1 hour.

Data: the two real RID listings of the measurement (rid_listings.json, copied verbatim with their highlights).
No network: FakeHTTPAI (tests/acceptance/transfix/transfix_harness.py) replaces urllib.request.urlopen under the
REAL translate._anthropic; `edit` reshapes its answer the way the real AI did (blank lines added / dropped /
moved, two lines merged).
Red tests: xfail(strict, raises=AssertionError). Unmarked tests are guards, green on main, must stay green.
Meaning, not sentences (G10): the stored rows are read for their line layout and their highlight items.
"""
import json
import logging
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_TF = _HERE.parent / "transfix"
if str(_TF) not in sys.path:
    sys.path.insert(0, str(_TF))

import transfix_harness as T  # noqa: E402
import slang_harness as S  # noqa: E402
from transfix_harness import FakeHTTPAI, Harness, set_vn_clock, setup_broker  # noqa: E402

L = pytest.mark.xfail(strict=True, raises=AssertionError,
                      reason="TRANSFIX2 L: blank-line change drops the translation")
G = pytest.mark.xfail(strict=True, raises=AssertionError,
                      reason="TRANSFIX2 G: line layout mismatch is not logged")
K = pytest.mark.xfail(strict=True, raises=AssertionError,
                      reason="TRANSFIX2 K: no boundary before the highlights block")

RID = json.loads((_HERE / "rid_listings.json").read_text(encoding="utf-8"))["listings"]
VILLA = RID["tg:e6d28179b59c"]      # 4 highlights, hashtag line last
HOUSE = RID["tg:ba1330ebbef2"]      # no highlights


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 12, 9, 0)          # Thu 12/11/2026 09:00 Vietnam
    setup_broker(h)
    return h


def _make(rid, name):
    lid = S.listing(name, desc=rid["text"], highlights=rid["highlights"], price=rid["price_vnd"], **S.FULL)
    assert len(rid["highlights"]) == (4 if rid is VILLA else 0)
    return lid


def _source(lid):
    import db
    from db import translations
    return translations.public_source_content(db.get_listing(lid))


def _layout(text):
    return [bool(line.strip()) for line in str(text or "").strip().split("\n")]


def _hl_out(fake, lang, highlights):
    return [fake._line(item, lang).strip() for item in highlights]


def _translate(monkeypatch, rid, lang, edit=None, name="Villa Son Thuy"):
    fake = FakeHTTPAI(mode="native")
    lid = _make(rid, name)
    if edit is not None:
        fake.edit = lambda out, lg: edit(out, lg, fake)
    T.install(monkeypatch, fake)
    T.run(lid, lang)
    assert fake.requests, "harness: the real _anthropic made no request (budget or key problem)"
    from db import translations
    return lid, fake, translations.get_content_translation(lid, lang)


def _assert_saved_in_source_layout(lid, fake, row, lang, rid):
    assert row is not None and row.get("provider") == "ai", "translation not stored"
    src = _source(lid)
    want_hl = _hl_out(fake, lang, rid["highlights"])
    assert row["highlights"] == want_hl, f"highlights {row['highlights']!r} != {want_hl!r}"
    assert _layout(row["text"]) == _layout(src["description"]), "description blank-line layout differs from source"
    leaked = [line for line in row["text"].split("\n") if line.strip() in want_hl]
    assert not leaked, f"highlight text inside the description: {leaked!r}"


# ------------------------------------------------------------ AI answer reshapers (the measured behaviours)
def _first_hl_index(lines, fake, lang):
    first = _hl_out(fake, lang, VILLA["highlights"])[0]
    return lines.index(first)


def blank_before_highlights(out, lang, fake):
    lines = out.split("\n")
    i = _first_hl_index(lines, fake, lang)
    return "\n".join(lines[:i] + [""] + lines[i:])


def blank_inside_description(out, lang, fake):
    lines = out.split("\n")                      # title line is followed directly by the address line
    return "\n".join(lines[:1] + [""] + lines[1:])


def drop_first_blank(out, lang, fake):
    lines = out.split("\n")
    i = lines.index("")
    return "\n".join(lines[:i] + lines[i + 1:])


def shift_blank_to_highlights(out, lang, fake):
    """Same TOTAL line count as the source: one blank dropped in the description, one added before the block."""
    return blank_before_highlights(drop_first_blank(out, lang, fake), lang, fake)


def drop_all_blanks(out, lang, fake):
    return "\n".join(line for line in out.split("\n") if line.strip())


def merge_last_two_highlights(out, lang, fake):
    lines = out.split("\n")
    return "\n".join(lines[:-2] + [lines[-2] + ", " + lines[-1]])


# ============================================================ L. blank lines never cost a translation
@pytest.mark.parametrize("lang", ["ko", "zh"])
def test_l_blank_line_before_highlights_is_saved(h, monkeypatch, lang):
    lid, fake, row = _translate(monkeypatch, VILLA, lang, blank_before_highlights)
    _assert_saved_in_source_layout(lid, fake, row, lang, VILLA)
    assert len(fake.requests) == 1, f"{len(fake.requests)} AI calls for an answer that only moved a blank line"


@pytest.mark.parametrize("edit", [blank_inside_description, drop_first_blank, drop_all_blanks],
                         ids=["blank_added_in_description", "blank_dropped", "all_blanks_dropped"])
def test_l_blank_line_change_in_description_is_saved(h, monkeypatch, edit):
    lid, fake, row = _translate(monkeypatch, VILLA, "ru", edit)
    _assert_saved_in_source_layout(lid, fake, row, "ru", VILLA)
    assert len(fake.requests) == 1


def test_l_moved_blank_keeps_highlights_out_of_the_description(h, monkeypatch):
    """Same total line count as the source (main saves it today) but every line after the move is shifted."""
    lid, fake, row = _translate(monkeypatch, VILLA, "en", shift_blank_to_highlights)
    _assert_saved_in_source_layout(lid, fake, row, "en", VILLA)


def test_l_listing_without_highlights_blank_change_is_saved(h, monkeypatch):
    """tg:ba1330ebbef2 failed once in the re-measure the same way (1 call, no log)."""
    lid, fake, row = _translate(monkeypatch, HOUSE, "en", drop_first_blank, name="Nha Le Do")
    _assert_saved_in_source_layout(lid, fake, row, "en", HOUSE)


# ============================================================ G. a real line mismatch: logged, asked again once
def test_g_merged_lines_logged_asked_again_nothing_stored(h, monkeypatch, caplog):
    caplog.set_level(logging.WARNING)
    lid, fake, row = _translate(monkeypatch, VILLA, "ko", merge_last_two_highlights)
    assert row is None or row.get("provider") != "ai", "a merged-lines answer was stored"
    assert len(fake.requests) == 2, f"{len(fake.requests)} AI calls (want exactly 2: first + one retry)"
    hits = [r for r in caplog.records if "line layout mismatch" in r.getMessage()]
    assert hits, "no 'line layout mismatch' warning logged"


def test_g_guard_merged_lines_on_first_call_only_is_saved_after_retry(h, monkeypatch):
    calls = [0]

    def first_only(out, lang, fake):
        calls[0] += 1
        return merge_last_two_highlights(out, lang, fake) if calls[0] == 1 else out
    lid, fake, row = _translate(monkeypatch, VILLA, "zh", first_only)
    assert len(fake.requests) == 2
    assert row is not None and row.get("provider") == "ai"
    assert row["highlights"] == _hl_out(fake, "zh", VILLA["highlights"])


def test_g_guard_failed_pair_is_not_asked_again_within_the_hour(h, monkeypatch):
    lid, fake, row = _translate(monkeypatch, VILLA, "ko", merge_last_two_highlights)
    assert len(fake.requests) == 2
    T.run(lid, "ko")
    assert len(fake.requests) == 2, "the failed pair was asked again inside the 1-hour lock (cost cap)"


# ============================================================ K. the AI sees where the highlights block starts
def test_k_highlights_block_is_separated_from_the_description(h, monkeypatch):
    lid, fake, row = _translate(monkeypatch, VILLA, "ko")
    sent = fake.requests[0][0].split("\n")
    first = next(i for i, line in enumerate(sent) if line.strip() == VILLA["highlights"][0])
    assert sent[first - 1].strip() == "", f"no blank line before the highlights block: {sent[first - 1]!r}"
    assert row is not None and row["highlights"] == _hl_out(fake, "ko", VILLA["highlights"])
    assert _layout(row["text"]) == _layout(_source(lid)["description"])


# ============================================================ guards (green on main)
@pytest.mark.parametrize("lang", ["en", "ru"])
def test_guard_exact_answer_saved_in_one_call(h, monkeypatch, lang):
    lid, fake, row = _translate(monkeypatch, VILLA, lang)
    _assert_saved_in_source_layout(lid, fake, row, lang, VILLA)
    assert len(fake.requests) == 1


_FAKE_PHONES = {                                  # fake numbers only (0900000NNN), never a real phone in git
    "description": "0900000000",                  # already in VILLA["text"]: "Phone/Zalo/WhatsApp: 0900000000"
    "highlights": "0900000101",
    "custom_amenities": "0900000102",
}


def _digits_re(number):
    import re
    return re.compile(r"[\s.\-]*".join(number))  # also catches "0900 000 101", "0900.000.101"


def _phone_listing():
    """VILLA with a fake phone in each broker-typed field; checks the DB really stores them (no write-time strip)."""
    import db
    highlights = list(VILLA["highlights"]) + ["Zalo đặt lịch xem nhà " + _FAKE_PHONES["highlights"]]
    lid = S.listing("Villa Son Thuy", desc=VILLA["text"], highlights=highlights, price=VILLA["price_vnd"],
                    **dict(S.FULL, amenities=["pool", "Hỏi chủ nhà " + _FAKE_PHONES["custom_amenities"]]))
    parsed = db.get_listing(lid)["parsed"]
    raw = {"description": parsed.get("description") or "",
           "highlights": list(parsed.get("highlights") or []),
           "custom_amenities": [a for a in parsed.get("amenities") or [] if isinstance(a, str) and a != "pool"]}
    for field, number in _FAKE_PHONES.items():
        assert _digits_re(number).search(_joined(raw[field])), f"harness: {field} lost its phone before translation"
    return lid, raw


def _joined(value):
    return "\n".join(value) if isinstance(value, list) else str(value or "")


def _sent_to_ai(monkeypatch, lid):
    fake = FakeHTTPAI(mode="native")
    T.install(monkeypatch, fake)
    T.run(lid, "en")
    assert fake.requests, "harness: the real _anthropic made no request (budget or key problem)"
    sent = "\n".join(source for source, _lang in fake.requests)
    assert "Khu Sơn Thủy" in sent, "harness: the description was not sent"
    return sent


def test_guard_no_phone_reaches_the_ai(h, monkeypatch):
    """No phone number from any broker-typed field reaches the AI translator (description, highlight, amenity).

    The path has TWO phone filters, each guarded on its own (one test per layer):
      layer 1  db/translations.public_source_content (translations.py:43, 64, 68) runs
               db/descsrc.clean_public_text -> descsrc._scan_phones (descsrc.py:862) on the description
               (through public_source_text -> descsrc.public_description), every highlight, every typed amenity.
      layer 2  translate._anthropic: safe_text = strip_phone_numbers(text) (translate.py:375), last step
               before the HTTP request.  Guarded by test_guard_ai_call_strips_phones_itself.
    The harness stores the texts as typed (no write-time stripping); _phone_listing checks that in the DB.

    Mutations that turn THIS test red (measured 12/11/2026 on fb18cd8, each undone with git checkout):
      M1 db/translations.py:43 `return public_description(listing)` ->
         `return (listing.get("parsed") or {}).get("description") or ""`
      M2 db/translations.py:68 highlights `clean_public_text(value) for value` -> `value for value`
      M3 db/translations.py:64 custom amenities `clean_public_text(value) for value` -> `value for value`
    The end-to-end check alone stayed green under M1-M3 (layer 2 still caught the numbers), hence the
    layer-1 check on public_source_content.  The old version of this test was green under the coordinator's
    two mutations for another reason: translate.py ~744 (listing_for_public_render) and ~557 (the
    include_extras=False branch) are not on this path (the send thread calls include_extras=True).
    """
    lid, _raw = _phone_listing()
    content = _source(lid)
    for field, number in _FAKE_PHONES.items():
        assert not _digits_re(number).search(_joined(content[field])), (
            f"phone number from {field} left in the translation source")
    sent = _sent_to_ai(monkeypatch, lid)
    for field, number in _FAKE_PHONES.items():
        assert not _digits_re(number).search(sent), f"phone number from {field} sent to the AI"


def test_guard_ai_call_strips_phones_itself(h, monkeypatch):
    """Layer 2 alone: even when the source content is NOT cleaned, the AI call removes every phone.

    public_source_content is replaced by the raw stored texts (layer 1 switched off), so only
    translate._anthropic (translate.py:375 safe_text = strip_phone_numbers(text)) stands between the numbers
    and the HTTP request.
    Mutation that turns this test red (measured 12/11/2026 on fb18cd8, undone with git checkout):
      M4 translate.py:375 `safe_text = strip_phone_numbers(text).strip()` -> `safe_text = text.strip()`
    """
    from db import translations
    lid, raw = _phone_listing()
    monkeypatch.setattr(translations, "public_source_content", lambda listing: dict(raw))
    sent = _sent_to_ai(monkeypatch, lid)
    for field, number in _FAKE_PHONES.items():
        assert not _digits_re(number).search(sent), f"phone number from {field} sent to the AI"
