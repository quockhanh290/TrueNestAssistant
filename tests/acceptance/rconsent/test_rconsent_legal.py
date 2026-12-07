"""RENTERCONSENT, the documents (Khanh 07/12 Q1 + Q2): one tap agrees to Terms + Privacy; a public /legal page (vi/en);
Terms say Ember is open to renters invited by an agent; Privacy section 6 counts the /s/ tick box; new versions (the
existing broker gate then asks every agent again)."""
import json
import pathlib
import re
import sys

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("ux_fix_2026_11_23", "renterui1", "multi"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ux_harness import Web, world  # noqa: E402
from rconsent_harness import plain, prod  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[3]
LEGAL = ROOT / "docs" / "legal" / "current"
OLD_VERSION = "2026-12-06"            # tos + privacy on origin/main 180d7e0a
TOS_OPEN_VI = "Ember đang mở cho người thuê được môi giới mời"
PRIVACY_TICK_VI = "hoặc tích ô đồng ý trên trang đặt lịch xem"


def _read(name):
    return (LEGAL / name).read_text(encoding="utf-8")


def _section(text, number):
    m = re.search(rf"^## {number}\..*?(?=^## \d+\.|\Z)", text, re.S | re.M)
    assert m, f"section {number} not found"
    return m.group(0)


def test_terms_say_ember_is_open_to_invited_renters():
    vi, en = _read("tos.vi.md"), _read("tos.en.md")
    assert "chưa mở cho người thuê" not in vi
    assert TOS_OPEN_VI in vi
    assert "not yet open to renters" not in en
    assert re.search(r"Ember is open to renters invited by an agent", en), "en Terms: «Ember is open to renters " \
                                                                          "invited by an agent»"


def test_privacy_section_6_counts_the_booking_tick_box():
    vi, en = _section(_read("privacy.vi.md"), 6), _section(_read("privacy.en.md"), 6)
    assert PRIVACY_TICK_VI in vi
    assert re.search(r"tick(ing)? the consent box on the viewing booking page", en), en


def test_new_versions_in_code_and_versions_json():
    consent = prod("db.consent")
    versions = json.loads((LEGAL / "VERSIONS.json").read_text(encoding="utf-8"))
    assert consent.TOS_VERSION != OLD_VERSION and consent.PRIVACY_VERSION != OLD_VERSION
    assert versions["tos"]["version"] == consent.TOS_VERSION
    assert versions["privacy"]["version"] == consent.PRIVACY_VERSION


@pytest.mark.parametrize("doc,lang,needle", [
    ("privacy", "vi", PRIVACY_TICK_VI), ("tos", "vi", TOS_OPEN_VI),
    ("privacy", "en", "Legal basis and your consent"), ("tos", "en", "Ember is open to renters invited by an agent"),
    ("privacy", "ru", "Legal basis and your consent"), ("privacy", "zh", "Legal basis and your consent"),
    ("privacy", "ko", "Legal basis and your consent")])
def test_public_legal_page_without_login(monkeypatch, tmp_path, doc, lang, needle):
    world(monkeypatch, tmp_path)
    with Web() as w:
        status, page = w.call("GET", f"/legal/{doc}?lang={lang}")
    assert status == 200, (status, str(page)[:200])
    assert isinstance(page, str) and "<html" in page.lower()
    assert needle in plain(page)

