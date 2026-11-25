"""v3 Lich ranh: gates that need no browser (spec §0, §1, §5; CLAUDE.md "Cổng kiểm khi nộp một màn giao diện").
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
"""
import re

import pytest

from s3_harness import EN, INDEX, PAGE_CSS, PAGE_JS, S3_KEYS, VI

HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
LANGS = ("en", "vi", "ru", "zh", "ko")
SAME_OK = {"s3_homes_meta", "s3_band_range"}      # pure templates, may read the same in every language


def _read(path):
    assert path.is_file(), f"{path.name} does not exist"
    return path.read_text(encoding="utf-8")


def _strip_comments(src):
    return re.sub(r"/\*.*?\*/", "", re.sub(r"(?m)^\s*//.*$", "", src), flags=re.S)


@pytest.mark.parametrize("path", [PAGE_JS, PAGE_CSS], ids=lambda p: p.name)
def test_no_hex_colour_outside_tokens(path):
    found = HEX.findall(_strip_comments(_read(path)))
    assert not found, f"{path.name} writes colours by hex {found[:5]}; colours go through v3/tokens.css only"


def test_page_stays_in_its_layer():
    src = _strip_comments(_read(PAGE_JS))
    for bad in ("window.Telegram", "location.", "fetch("):
        assert bad not in src, f"pages-schedule3.js uses {bad!r}: only platform.js / api2.js may (spec §1)"
    # spec §1: today comes from the server, never from the phone clock
    assert "Date.now()" not in src, "pages-schedule3.js reads the phone clock; 'today' must be data.today"


def _sources(html):
    return re.findall(r'<script[^>]+src="([^"]+)"', html)


def test_index_loads_the_v3_page_before_the_v2_one_and_for_renters():
    html = _read(INDEX)
    srcs = _sources(html)
    names = [s.split("?")[0] for s in srcs]
    assert "/static/v3/pages-schedule3.js" in names, "v3/index.html does not load pages-schedule3.js"
    assert "/static/shared/day-picker.js" in names, "v3/index.html does not load the shared day picker"
    assert names.index("/static/v3/pages-schedule3.js") < names.index("/static/v2/pages-schedule.js"), \
        "pages-schedule3.js must run before v2 pages-schedule.js so the v3 route wins"
    assert names.index("/static/shared/day-picker.js") < names.index("/static/v3/pages-schedule3.js")
    broker_only = re.search(r"BROKER_ONLY\s*=\s*\[([^\]]*)\]", html)
    assert broker_only, "BROKER_ONLY list not found in v3/index.html"
    assert "pages-schedule3" not in broker_only.group(1) and "day-picker" not in broker_only.group(1), \
        "the renter screen files must load in renter mode (not in BROKER_ONLY)"
    for css in ("/static/v3/schedule3.css", "/static/shared/day-picker.css"):
        assert f'href="{css}"' in html, f"v3/index.html does not link {css}"


def test_new_copy_in_five_languages():
    from renter import renter_text
    texts = {lang: renter_text.public_schedule_texts(lang) for lang in LANGS}
    for lang in LANGS:
        missing = [k for k in S3_KEYS if not str(texts[lang].get(k) or "").strip()]
        assert not missing, f"{lang}: schedule texts lack {missing}"
    for lang in ("ru", "zh", "ko"):
        same = [k for k in S3_KEYS if k not in SAME_OK and texts[lang][k] == texts["en"][k]]
        assert not same, f"{lang} copies the English text for {same}"
    for key, want in VI.items():
        assert texts["vi"][key] == want, (key, texts["vi"][key])
    for key, want in EN.items():
        assert texts["en"][key] == want, (key, texts["en"][key])
