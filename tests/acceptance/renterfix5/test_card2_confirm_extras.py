"""CARD2 (TK3 walk 20/11): the renter confirm card shows the soft wishes the reader saved, and the finalise note is said once."""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from test_renterfix5_bot import Env, LANGS, prod, rw  # noqa: E402,F401

# Real request of TK3 on staging (code 3eb14918b2d3): the exact parsed fields the bot saved.
TK3_TEXT = ("Looking for a 2 bedroom apartment near My Khe beach, budget around 15 million VND per month, moving in around "
            "December 1 for 6 months. Need a pool and gym, I have one small cat.")
TK3_FIELDS = {"accepted_bedrooms": [2], "amenities": ["pool", "gym", "near beach"],
              "areas": [{"district": "Sơn Trà", "name": "Sơn Trà", "ward": None}], "bedrooms": 2, "district": "Sơn Trà",
              "lease_months": 6, "max_price": 15000000, "move_in": "2026-12-01", "pets": "allowed",
              "want_amenities": ["pool", "gym"]}


def _confirm(lang, fields):
    feat = prod("renter.feat_renter")
    draft = {"language": lang, "token": "tok", "step": "confirm", "parsed_fields": fields, "original_text": TK3_TEXT}
    return feat._step_view(draft)[0]


def test_confirm_card_shows_lease_amenities_and_pets_in_every_language():
    t = prod("renter.renter_text")
    for lang in LANGS:
        body = _confirm(lang, TK3_FIELDS)
        assert t.get("summary_lease", lang, n=6) in body, lang
        assert t.get("edit_pets_yes", lang) in body, lang
        assert t.get("edit_note_miniapp", lang) in body, lang
    en = _confirm("en", TK3_FIELDS)
    assert "6 months" in en and "pool" in en.lower() and "gym" in en.lower()


def test_confirm_card_without_soft_wishes_has_no_extra_line():
    t = prod("renter.renter_text")
    plain = {k: v for k, v in TK3_FIELDS.items() if k not in ("lease_months", "pets", "amenities", "want_amenities")}
    for lang in LANGS:
        assert t.get("summary_lease", lang, n=6) not in _confirm(lang, plain)
        assert _confirm(lang, plain).count("\n") == _confirm(lang, TK3_FIELDS).count("\n") - 1


def test_finalise_note_is_on_the_confirm_card_only():
    t = prod("renter.renter_text")
    feat = prod("renter.feat_renter")
    for lang in LANGS:
        for step in ("text", "edit"):
            draft = {"language": lang, "token": "tok", "step": step, "parsed_fields": {}, "original_text": ""}
            body = feat._step_view(draft)[0]
            assert t.get("edit_note_temp", lang) not in body and t.get("edit_note_miniapp", lang) not in body, (lang, step)
        assert t.get("edit_note_miniapp", lang) in _confirm(lang, TK3_FIELDS)


def test_the_real_tk3_sentence_reaches_the_card_through_the_bot(rw, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = Env(rw, 886400).say(TK3_TEXT, "en")
    body = out[0]["text"]
    assert "6 months" in body or "pool" in body.lower() or "pets" in body.lower(), body
