"""2C file checks: the new UI files use colours only through tokens.css (CLAUDE.md gate: no hex outside tokens.css),
the page map in docs/design names the renter hub, and CLAUDE.md records the Offers button-row exception (owner 06/11).
Spec: .coord/clientbot/2c/spec.md sections 9 and 10."""
import re

import pytest

from c2_harness import ROOT, ui_files

HEX = re.compile(r"#[0-9a-fA-F]{3,6}\b")


@pytest.mark.parametrize("path", ui_files(), ids=lambda p: p.name)
def test_new_ui_file_exists_and_has_no_hex_colour(path):
    assert path.exists(), f"{path.name} is the file the spec names for the hub"
    text = path.read_text(encoding="utf-8")
    assert HEX.findall(text) == [], HEX.findall(text)[:5]


def test_page_map_names_the_renter_hub():
    doc = (ROOT / "docs" / "design" / "navigation-2026-10-17.md").read_text(encoding="utf-8")
    for needle in ("/v2/me", "/me/privacy", "/history/"):
        assert needle in doc, needle


def test_claude_md_records_the_offers_button_row_exception():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    hits = [line for line in text.splitlines() if "Bỏ qua" in line and "Đề xuất" in line]
    assert hits, "CLAUDE.md: the Offers screen may show Shortlist / Skip under each home (owner 06/11)"
