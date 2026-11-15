"""LABELS-KZR acceptance: the ko/zh/ru label table in data/listing_codes.json.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 23/10: ko, zh and ru posts printed English labels because the code
table only had vi/en (listing_codes.label falls back to the value,
listing_codes.py:475-477, and post_template.build_post asks it for "en" when
lang is not vi/en, post_template.py:107). The labels are translated once and
stored in data/listing_codes.json; the owner reviews the table before commit.
Spec: _spec_labels_kzr.md sections B and C.

These tests read the file on disk, never the in-memory table, so the stored
data is what is checked.
"""
import pytest

import db.send_message as send_message
from listings import post_template
from kzr_harness import KZR, SAME_AS_EN_ALLOWED, codes_file


# Letters only Vietnamese uses; a ko/zh/ru label must not be a copied vi text.
VI_LETTERS = set("ăâđêôơưĂÂĐÊÔƠƯ"
                 "áàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ")


def _label_entries():
    """(group, code, entry) for every entry that has an en label.

    Groups are found in the file itself (not a fixed list), so a group
    added later with an en label is covered too."""
    out = []
    for group, entries in codes_file().items():
        if not isinstance(entries, dict):
            continue
        for code, entry in entries.items():
            if isinstance(entry, dict) and isinstance(entry.get("en"), str):
                out.append((group, code, entry))
    assert len(out) >= 71, f"expected the 71 labelled codes of main, found {len(out)}"
    return out


@pytest.mark.parametrize("lang", KZR)
def test_every_labelled_code_has_a_non_empty_label_in_the_language(lang):
    missing = [f"{g}.{c}" for g, c, e in _label_entries()
               if not (isinstance(e.get(lang), str) and e[lang].strip())]
    assert not missing, f"{len(missing)} codes have no {lang} label: {missing}"


@pytest.mark.parametrize("lang", KZR)
def test_label_is_not_the_english_label_except_the_listed_brand_words(lang):
    entries = _label_entries()
    missing = [f"{g}.{c}" for g, c, e in entries if not e.get(lang)]
    assert not missing, f"no {lang} label for {missing}"
    same = [f"{g}.{c}={e[lang]!r}" for g, c, e in entries
            if e[lang].strip().casefold() == e["en"].strip().casefold()
            and SAME_AS_EN_ALLOWED.get((lang, g, c)) != e[lang]]
    assert not same, f"{lang} labels still equal to the en label: {same}"


@pytest.mark.parametrize("lang", KZR)
def test_label_is_not_a_vietnamese_text_or_a_raw_code(lang):
    entries = _label_entries()
    bad = []
    for group, code, entry in entries:
        value = entry.get(lang) or ""
        if (not value or value == code or value == entry.get("vi")
                or set(value) & VI_LETTERS):
            bad.append(f"{group}.{code}={value!r}")
    assert not bad, f"{lang} labels missing, raw code or Vietnamese: {bad}"


def test_each_listed_brand_word_is_stored_exactly():
    table = codes_file()
    for (lang, group, code), value in SAME_AS_EN_ALLOWED.items():
        stored = table[group][code].get(lang)
        assert stored == value, f"{lang} {group}.{code}: stored {stored!r}, allowed {value!r}"


@pytest.mark.parametrize("lang", KZR)
def test_property_type_and_furnishing_match_the_post_and_send_tables(lang):
    """One wording per code: the stored label equals the two hard-coded
    tables still used for ko/zh/ru (post_template.py:16-22 LANG_TABLES and
    db/send_message.py:9-21 PTYPE_MAP/FURN_MAP, which
    tests/test_sendlink_tables_match.py keeps equal to each other)."""
    table = codes_file()
    for group, send_map in (("property_type", send_message.PTYPE_MAP),
                            ("furnishing", send_message.FURN_MAP)):
        post_map = post_template.LANG_TABLES[lang][group]
        for code in sorted(set(post_map) | set(send_map[lang])):
            stored = table[group][code].get(lang)
            assert stored, f"no {lang} label for {group}.{code}"
            assert post_map.get(code) == stored, (
                f"post table {lang} {group}.{code}={post_map.get(code)!r}, file {stored!r}")
            assert send_map[lang].get(code) == stored, (
                f"send table {lang} {group}.{code}={send_map[lang].get(code)!r}, file {stored!r}")
