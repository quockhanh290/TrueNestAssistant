"""BOOKMARK3 12/12 (Khanh: «Đổi hết dấu trang»): the save / shortlist / kept icon of the renter app v3 is the bookmark,
like /m/ and /s/ (webapp/share.py _BM_PATH, ba19c8ab). The heart stays only where it means «liked» (debrief verdict)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / "webapp" / "static" / "v3"
BOOKMARK_D = "m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"


def test_the_icon_set_has_the_same_bookmark_as_m_and_s():
    ui2 = (ROOT / "webapp" / "static" / "v2" / "ui2.js").read_text(encoding="utf-8")
    m = re.search(r"\bbookmark:\s*'([^']*)'", ui2)
    assert m and BOOKMARK_D in m.group(1), "UI.ICON.bookmark missing"
    share = (ROOT / "webapp" / "share.py").read_text(encoding="utf-8")
    assert BOOKMARK_D in share


def test_save_shortlist_and_kept_use_the_bookmark_not_the_heart():
    for name in ("pages-r3-offers.js", "pages-r3-me.js", "pages-xboard.js"):
        text = (V3 / name).read_text(encoding="utf-8")
        assert not re.search(r"'heart'|I\.heart\(|ICON\.heart", text), name
        assert re.search(r"'bookmark'|I\.bookmark\(", text), name


def test_the_debrief_liked_heart_is_kept():
    assert "liked: ['heart'" in (V3 / "pages-r3-debrief.js").read_text(encoding="utf-8")
