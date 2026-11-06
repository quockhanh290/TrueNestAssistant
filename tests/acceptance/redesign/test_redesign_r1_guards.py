"""REDESIGN R1 guards (Claude Opus, 05/11; rule R21). GREEN ON MAIN ON PpurPOSE: they keep two CLAUDE.md
gate rules true while R1 rewrites the UI files (gate list 'Cổng kiểm khi nộp một màn giao diện').
Spec: .coord/redesign/spec-r1.md section 8. These are source scans by design: the gate rule itself is a search.
"""
import pathlib
import re

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "bot.py").exists())
V2 = ROOT / "webapp" / "static" / "v2"
UI_FILES = sorted(p for p in V2.iterdir() if p.suffix in (".js", ".css") and p.name != "tokens.css")
PLATFORM_OK = {"platform.js"} | {p.name for p in V2.glob("api*.js")}
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
ACCESS = re.compile(r"window\.Telegram|\blocation\s*\.|\bfetch\s*\(")


def _code(text):
    """Drop comments so a note that names the rule is not a hit."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"(^|[^:'\"])//[^\n]*", r"\1", text)


def test_ui_file_list_is_not_empty():
    names = {p.name for p in UI_FILES}
    assert {"ui2.js", "pages-listings.js", "pages-hub.js", "pages-more.js", "app2.css"} <= names, names


def test_no_hex_colour_outside_tokens():
    hits = [(p.name, m.group(0)) for p in UI_FILES for m in HEX.finditer(_code(p.read_text(encoding="utf-8")))]
    assert not hits, hits


def test_telegram_location_fetch_only_in_platform_and_api():
    hits = [(p.name, m.group(0)) for p in UI_FILES if p.suffix == ".js" and p.name not in PLATFORM_OK
            for m in ACCESS.finditer(_code(p.read_text(encoding="utf-8")))]
    assert not hits, hits


def test_scanner_catches_a_planted_hit():
    """The scan itself can fail: a planted hex and a planted fetch are found."""
    assert HEX.search(_code("a{color:#1a2b3c}")) and ACCESS.search(_code("x = fetch('/api')"))
    assert not HEX.search(_code("/* #fff */ a{}")) and not ACCESS.search(_code("// fetch(x)"))
