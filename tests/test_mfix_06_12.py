"""MFIX 06/12: /m/ row keeps ?lang=en, row address == detail address, English client budget has no stray 'tr'."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "webapp"))

import _layout  # noqa: E402,F401
import broker_page  # noqa: E402
import share  # noqa: E402


def _item(parsed):
    return {"id": "tg:1", "created_at": 0, "price": 12_000_000, "ptype": "apartment", "area": parsed.get("district", ""),
            "beds": 1, "baths": 1, "m2": 40, "street": "Bach Dang", "soon": False, "photos": [], "parsed": parsed}


PARSED = {"district": "Hải Châu", "ward": "Thạch Thang", "street": "12 Bach Dang", "property_type": "apartment"}


@pytest.mark.parametrize("lang,has", [("en", True), ("vi", False)])
def test_row_link_keeps_lang(lang, has):
    html = broker_page._row(_item(PARSED), lang, "khanh")
    href = re.search(r'href="(/m/[^"]+)"', html).group(1)
    assert href.endswith("?lang=en") is has, href


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_row_address_equals_detail_address(lang):
    html = broker_page._row(_item(PARSED), lang, "khanh")
    where = re.search(r'class="v3-where">([^<]*)<', html).group(1)
    lst = {"id": "tg:1", "parsed": PARSED, "status": "active", "photos": "[]"}
    detail = share._facts(lst, 1, lang, stock=True)["area_label"]
    assert where == detail and where


@pytest.mark.skipif(not shutil.which("node"), reason="node missing")
@pytest.mark.parametrize("lang,expect", [("en", "35M – 60M"), ("vi", "35 – 60 tr")])
def test_client_budget_text_unit(lang, expect):
    js = (ROOT / "webapp/static/v3/pages-clients.js").read_text(encoding="utf-8")
    m = re.search(r"  function budgetText\(c\) \{.*?\n  \}\n", js, re.S)
    code = """
const lang=%r; const UI={lang:()=>lang,fmtPrice:v=>{const s=(Math.round(v/1e5)/10).toString();return lang==='en'?s+'M':s.replace('.',',')+'tr';}};
function n0(v){var n=Number(v);return isFinite(n)?n:0;}
%s
console.log(budgetText({budget_min:35e6,budget_max:60e6}));""" % (lang, m.group(0))
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30, encoding="utf-8")
    assert out.stdout.strip() == expect, out.stdout + out.stderr
