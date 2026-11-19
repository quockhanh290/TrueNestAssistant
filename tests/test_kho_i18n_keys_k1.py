"""K1 (review 19/11): every /kho language carries exactly the English key set (no silent English fallback)."""
import json
import pathlib
import shutil
import subprocess

import pytest

SRC = pathlib.Path(__file__).resolve().parent.parent / "webapp" / "static" / "kho" / "kho-i18n.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(not NODE, reason="node not installed")

SCRIPT = ("const K=require(%s);const o={};for(const l of K.LANGS){o[l]=K.STRINGS[l];}"
          "process.stdout.write(JSON.stringify(o));" % json.dumps(str(SRC)))


@pytest.fixture(scope="module")
def tables():
    out = subprocess.run([NODE, "-e", SCRIPT], capture_output=True, check=True, timeout=30)
    return json.loads(out.stdout.decode("utf-8"))


@pytest.mark.parametrize("lang", ["vi", "ko", "zh", "ru"])
def test_same_keys_as_english(tables, lang):
    en, other = set(tables["en"]), set(tables[lang])
    assert en - other == set(), f"{lang} thieu khoa: {sorted(en - other)}"
    assert other - en == set(), f"{lang} thua khoa: {sorted(other - en)}"


@pytest.mark.parametrize("lang", ["ko", "zh", "ru"])
def test_placeholders_match_english(tables, lang):
    import re
    ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))
    for key, text in tables["en"].items():
        assert ph(tables[lang][key]) == ph(text), (lang, key)


def test_price_bands_use_native_unit(tables):
    assert "만" in tables["ko"]["price.0-8"] and "万" in tables["zh"]["price.0-8"]
    assert "млн" in tables["ru"]["price.0-8"]
