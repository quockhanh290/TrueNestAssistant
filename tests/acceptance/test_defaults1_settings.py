"""DEFAULTS1 rule 7 acceptance (Opus, 29/11/2026). Spec: docs/specs/defaults1-2026-11-29.md L7.
The coder must not edit, rename, skip or xfail this file.

The "Không dùng mặc định" answer sends the broker to Cài đặt › Mặc định khi đăng căn, so that mini app
screen must exist in v3. Measured on main a0b573f1: GET/PUT /api/listing-defaults exist, no page in
webapp/static calls them, no /settings/defaults route. Public surface only: the route URL, the row on
/settings, the API path, and the rule that pages never call fetch themselves (CLAUDE.md A/B8).
These static checks do not replace the 390px screenshots Khanh must approve (new screen, no mock).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V3 = ROOT / "webapp" / "static" / "v3"
ROUTE = re.compile(r"""route\(\s*['"]/settings/defaults['"]""")


def _v3_js():
    files = sorted(V3.glob("*.js"))
    assert files, "setup: no v3 scripts"
    return {p.name: p.read_text(encoding="utf-8") for p in files}


def test_v3_has_listing_defaults_route():
    hits = [n for n, s in _v3_js().items() if ROUTE.search(s)]
    assert len(hits) == 1, f"DEFAULTS1 L7: route /settings/defaults registered in {hits}"


def test_settings_page_links_the_defaults_screen():
    src = _v3_js().get("pages-settings.js", "")
    assert src, "setup: pages-settings.js"
    body = ROUTE.split(src)[0] if ROUTE.search(src) else src
    assert re.search(r"""to:\s*['"]/settings/defaults['"]""", body), \
        "DEFAULTS1 L7: /settings must list a row to /settings/defaults"


def test_defaults_screen_uses_the_api_layer_only():
    js = _v3_js()
    page = [n for n, s in js.items() if ROUTE.search(s)]
    assert page, "DEFAULTS1 L7: no defaults screen"
    api_files = [p for p in (ROOT / "webapp" / "static").rglob("api*.js")]
    assert any("/api/listing-defaults" in p.read_text(encoding="utf-8") for p in api_files), \
        "the API layer must expose GET/PUT /api/listing-defaults"
    assert "fetch(" not in js[page[0]], "pages never call fetch themselves"
