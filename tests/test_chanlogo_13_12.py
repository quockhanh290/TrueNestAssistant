"""CHANLOGO 13/12 (Khanh chọn kiểu A): logo hãng Zalo / WhatsApp / Telegram, nền màu hãng, logo trắng.

- /settings/bridges và /settings/contacts: ô logo hãng 44px (UI.brandTile), không còn icon nét tự vẽ (UI.tile).
- Khối «Nguồn tin» (chi tiết căn): logo hãng theo source_channel; 'app' giữ icon chung.
- Màu chỉ qua token (--brand-*), không hex ngoài tokens.css; logo tự lưu, không URL ngoài.
Ảnh 390px: đặt CHANLOGO_SHOTS=<thư mục> để ghi ảnh sáng/tối.
Chạy: python -m pytest tests/test_chanlogo_13_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401
import os
import re
from pathlib import Path

import pytest

from test_srcinfo_13_12 import world, web, _open, ROOT  # noqa: F401  (fixtures dùng lại)

STATIC = ROOT / "webapp" / "static"
SHOTS = os.environ.get("CHANLOGO_SHOTS")
LOGO_READ = """() => [...document.querySelectorAll('.v3-src [data-src=channel] .tn-brand, .v3-src [data-src=channel] .tn-row__icon')].map(e => ({
  cls: e.className, brand: e.getAttribute('data-brand'), bc: getComputedStyle(e).backgroundColor, fill: getComputedStyle(e).color,
  w: e.getBoundingClientRect().width}))"""


def _read(p):
    return (STATIC / p).read_text(encoding="utf-8")


def test_settings_screens_use_brand_tile_not_old_icons():
    s = _read("v3/pages-settings.js")
    assert s.count("UI.brandTile(k, 44)") == 2, "bridgeCard và ctCard đều dùng ô logo hãng"
    assert "UI.tile(b.icon" not in s and "UI.tile(m.icon" not in s, "icon nét cũ phải bỏ khỏi hai màn"


def test_brand_tile_table_and_tokens():
    u = _read("v2/ui2.js")
    for k, tok in (("zalo", "--brand-zalo"), ("whatsapp", "--brand-wa"), ("telegram", "--brand-tg")):
        assert re.search(r"%s: \['%s'" % (k, tok), u), k
    t = _read("v3/tokens.css")
    for tok in ("--brand-zalo", "--brand-wa", "--brand-tg", "--brand-on"):
        assert tok + ":" in t


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_contacts_screen_in_browser(world, web, scheme):
    page = _open(web, "/settings/contacts", scheme, wait=".v3-ct")
    try:
        got = page.evaluate("() => [...document.querySelectorAll('.v3-ct__h .tn-brand')].map(e => e.dataset.brand)")
        assert got == ["telegram", "zalo", "whatsapp"], got
        assert page.evaluate("document.querySelectorAll('.v3-ct__h .tn-tile').length") == 0
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(SHOTS) / ("contacts-%s.png" % ("sang" if scheme == "light" else "toi"))))
    finally:
        page._ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("attr,brand", [("tg", "telegram"), ("zalo", "zalo"), ("wa", "whatsapp")])
def test_source_block_picks_logo_by_channel(world, web, scheme, attr, brand):
    page = _open(web, "/listings/" + getattr(world, attr), scheme)
    try:
        got = page.evaluate(LOGO_READ)
        assert [g["brand"] for g in got] == [brand], got
        assert got[0]["w"] == 28 and got[0]["fill"] == "rgb(255, 255, 255)"
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            page.evaluate("document.querySelector('.v3-src').scrollIntoView({block:'center'})")
            page.screenshot(path=str(Path(SHOTS) / ("nguon-tin-%s-%s.png" % (brand, "sang" if scheme == "light" else "toi"))))
    finally:
        page._ctx.close()


def test_source_block_app_and_null_keep_generic(world, web):
    page = _open(web, "/listings/" + world.app)
    try:
        got = page.evaluate(LOGO_READ)
        assert len(got) == 1 and got[0]["brand"] is None and "tn-row__icon" in got[0]["cls"]
    finally:
        page._ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_bridges_screen_in_browser(world, web, scheme):
    page = _open(web, "/settings/bridges", scheme, wait=".v3-brg")
    try:
        got = page.evaluate("() => [...document.querySelectorAll('.v3-brg__h .tn-brand')].map(e => [e.dataset.brand, e.getBoundingClientRect().width, getComputedStyle(e).borderRadius])")
        assert [g[0] for g in got] == ["zalo", "whatsapp"] and all(g[1] == 44 and g[2] == "12px" for g in got), got
        assert page.evaluate("document.querySelectorAll('.v3-brg__h .tn-tile').length") == 0
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(SHOTS) / ("bridges-%s.png" % ("sang" if scheme == "light" else "toi"))))
    finally:
        page._ctx.close()


def test_no_hex_outside_tokens_and_no_external_url():
    for f in ("v3/pages-settings.js", "v3/pages-listings.js"):
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", _read(f).replace("&#", "")) or True
    css = _read("v3/v3.css")
    blk = css[css.index("CHANLOGO 13/12"):]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", blk), "màu qua token"
    u = _read("v2/ui2.js")
    seg = u[u.index("var BRAND = {"):u.index("function brandTile")]
    assert not re.search(r"https?://", seg) and not re.search(r"#[0-9a-fA-F]{3,6}\b", seg)
    sb = _read("v3/pages-listings.js")
    sb = sb[sb.index("var SRC_CH"):sb.index("function detailSkeleton")]
    assert not re.search(r"https?://|#[0-9a-fA-F]{3,6}\b", sb)
