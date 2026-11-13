"""AMENEN acceptance: highlight ("tien ich") lines of the client message are
translated from one fixed table; free text is folded; vi is untouched."""
import json
import os
import re
import subprocess
import tempfile
import unicodedata

import pytest

from db import send_message

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MAIN = "52e0172"


def has_vi(text):
    d = unicodedata.normalize("NFD", text)
    marks = [c for i, c in enumerate(d) if unicodedata.combining(c) and i and ord(d[i - 1]) < 0x250]
    return bool(marks) or any(c in "đĐ" for c in text)


def listing(highlights):
    return {"id": 1, "parsed": {"district": "S\u01a1n Tr\u00e0", "bedrooms": 2.0,
            "price_vnd": 12_000_000.0, "building_name": "FTOA", "area_m2": 60.0,
            "property_type": "apartment", "highlights": highlights}}


HL = ["View bi\u1ec3n", "H\u1ed3 b\u01a1i", "G\u1ea7n ch\u1ee3 H\u00e0n"]


def line(lang, hl=HL):
    out = send_message._listing_brief(listing(hl), lang)
    return [x for x in out.splitlines() if "\u2728" in x][0]


def test_t1_en():
    s = line("en")
    assert "Sea view" in s and "Swimming pool" in s and "Gan cho Han" in s
    assert "View bi\u1ec3n" not in s and "H\u1ed3 b\u01a1i" not in s


@pytest.mark.parametrize("lang", ["ko", "zh", "ru"])
def test_t2_other_langs(lang):
    from core.highlight_i18n import HIGHLIGHT_I18N
    s = line(lang)
    assert not has_vi(s)
    assert HIGHLIGHT_I18N["View bi\u1ec3n"][lang] in s
    assert HIGHLIGHT_I18N["H\u1ed3 b\u01a1i"][lang] in s
    assert "Gan cho Han" in s


def test_t3_vi_unchanged():
    assert line("vi") == "   \u2728 View bi\u1ec3n, H\u1ed3 b\u01a1i, G\u1ea7n ch\u1ee3 H\u00e0n"


def test_t3b_vi_equals_main():
    code = ("import sys,json;sys.path.insert(0,'.');from db import send_message as m;"
            "L={'id':1,'parsed':%r};print(json.dumps(m._listing_brief(L,'vi')))" % listing(HL)["parsed"])
    with tempfile.TemporaryDirectory() as td:
        wt = os.path.join(td, "main")
        subprocess.run(["git", "-C", ROOT, "worktree", "add", "--detach", wt, MAIN],
                       capture_output=True, check=True)
        try:
            r = subprocess.run(["python", "-c", code], cwd=wt, capture_output=True,
                               text=True, encoding="utf8")
        finally:
            subprocess.run(["git", "-C", ROOT, "worktree", "remove", "--force", wt], capture_output=True)
    assert json.loads(r.stdout) == send_message._listing_brief(listing(HL), "vi")


def test_t4_bot_equals_api():
    from broker_clients import feat_sendclient
    from db import send_rules
    assert feat_sendclient._listing_brief is send_message._listing_brief
    assert feat_sendclient._build_client_message is send_message.build_client_message
    assert send_rules.build_client_message is send_message.build_client_message
    a = feat_sendclient._build_client_message({"name": "Ann"}, [listing(HL)], "anh", "en")
    b = send_rules.build_client_message({"name": "Ann"}, [listing(HL)], "anh", "en")
    assert a == b and "Sea view" in a


def test_t5_coverage():
    from intake import parser
    from broker_clients import feat_clients
    from core.highlight_i18n import HIGHLIGHT_I18N
    labels = {lab for _, lab in parser._HIGHLIGHT_PATTERNS} | set(feat_clients.ENRICH_ALL)
    assert labels <= set(HIGHLIGHT_I18N)
    for key, tr in HIGHLIGHT_I18N.items():
        for lang in ("en", "ko", "zh", "ru"):
            assert tr.get(lang, "").strip(), (key, lang)
            assert ("{0}" in key) == ("{0}" in tr[lang]), (key, lang)
        assert not has_vi(tr["en"]), key


def test_minutes_label_and_order():
    s = line("en", ["C\u00e1ch bi\u1ec3n 5 ph\u00fat \u0111i b\u1ed9", "Spa", "Ho Boi"])
    assert "5" in s and "Spa" in s and "Ho Boi" in s and not has_vi(s)
    assert s.index("5") < s.index("Spa") < s.index("Ho Boi")
