"""CONSENTGATE group 6: every sentence of spec section 8, word for word (vi + en).

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

The expected sentences are parsed from the table in docs/design/consent-gate-spec-2026-12-04.md section 8, so changing
a sentence means changing the spec and the code, never this file. Only a placeholder name may differ ({dd/mm} may be
written {date}). Where each sentence lives: see the CONTRACT at the top of consent_harness.py.
Red today: account.consent_text does not exist and the mini app sentences are not in webapp.broker_text.EN.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import BOT_CODES, MINI_CODES, ROOT, norm, prod, spec_sentences  # noqa: E402

V3 = ROOT / "webapp" / "static" / "v3"


@pytest.mark.parametrize("code", sorted(BOT_CODES))
def test_bot_sentence_word_for_word(code):
    vi, en = spec_sentences()[code]
    texts = getattr(prod("account.consent_text"), "TEXTS", None)
    assert isinstance(texts, dict), "account.consent_text.TEXTS is missing"
    entry = texts.get(BOT_CODES[code])
    assert entry, f"TEXTS[{BOT_CODES[code]!r}] is missing"
    assert norm(entry["vi"]) == norm(vi)
    assert norm(entry["en"]) == norm(en)


def _find_key(table, vi):
    hits = [k for k in table if norm(k) == norm(vi)]
    return hits[0] if hits else None


@pytest.mark.parametrize("code", MINI_CODES)
def test_mini_app_sentence_word_for_word(code):
    vi, en = spec_sentences()[code]
    en = en.replace("client introduction fee", "referral fee")     # referral fee: Khanh quyet 12/12 doi het ngay (spec in docs/design stays as approved)
    table = prod("webapp.broker_text").EN
    key = _find_key(table, vi)
    assert key is not None, f"{code}: the vi sentence is not a key of webapp.broker_text.EN"
    assert norm(table[key]) == norm(en), f"{code}: the en sentence differs"
    gen = (V3 / "i18n-en.js").read_text(encoding="utf-8")
    assert norm(table[key]) in norm(gen), f"{code}: i18n-en.js was not regenerated"
    pages = [p for p in V3.glob("*.js") if p.name != "i18n-en.js"]
    assert any(norm(vi) in norm(p.read_text(encoding="utf-8")) for p in pages), \
        f"{code}: the vi sentence is not written in any webapp/static/v3 page"
