"""DUPUPDATE2-L4b: 390px screenshots light/dark (not collected: no test_ prefix in the file name).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupupdate2_l4b/shots_l4b.py -q -p no:cacheprovider

Real mini app on a temporary SQLite, real Nhà Tốt pair D; PNGs (prefix l4b-) go to
D:/TrueNest/handoff-2026-11-17/dupupdate2-L4-shots/ (override with L4_SHOTS_DIR).
"""
import os
import sys
from pathlib import Path

L4 = Path(__file__).resolve().parents[1] / "dupupdate2_l4"
if str(L4) not in sys.path:
    sys.path.insert(0, str(L4))

import test_l4_page as t  # noqa: E402
from test_l4_page import h, pages  # noqa: E402,F401  (fixtures)

OUT = Path(os.environ.get("L4_SHOTS_DIR", r"D:\TrueNest\handoff-2026-11-17\dupupdate2-L4-shots"))


def _open(pages, prev, scheme, token):
    if prev is not None:
        prev.close()
        prev.close = lambda: None
    p = pages()
    p.m.page.set_viewport_size({"width": 390, "height": 844})
    p.m.page.add_init_script("window.Telegram && window.Telegram.WebApp && "
                             f"(window.Telegram.WebApp.colorScheme = '{scheme}');")
    t.open_screen(p, token)
    return p


def _shot(p, name, full=True):
    OUT.mkdir(parents=True, exist_ok=True)
    p.m.page.wait_for_timeout(300)
    p.m.page.screenshot(path=str(OUT / name), full_page=full)


def test_shots(h, pages):
    _old, _new, token = t.question(t.PAIR_D)
    p = None
    for scheme in ("light", "dark"):
        p = _open(pages, p, scheme, token)
        _shot(p, f"l4b-1-{'sang' if scheme == 'light' else 'toi'}-chon-het.png")
    for scheme in ("light", "dark"):
        p = _open(pages, p, scheme, token)
        p.m.tap('[data-dupu-fill="electricity_unit"]', "untick a fill")
        p.m.tap("[data-dupu-photos-pick]", "untick photos")
        _shot(p, f"l4b-2-{'sang' if scheme == 'light' else 'toi'}-bo-o-trong-va-anh.png")
    for scheme in ("light", "dark"):
        p = _open(pages, p, scheme, token)
        p.m.tap("[data-dupu-all]", "untick changed fields")
        _shot(p, f"l4b-3-{'sang' if scheme == 'light' else 'toi'}-chi-them-anh-o-trong.png", full=False)
    for scheme in ("light", "dark"):
        p = _open(pages, p, scheme, token)
        p.m.tap("[data-dupu-all]", "untick changed fields")
        p.m.tap("[data-dupu-fill-all]", "untick fills + photos")
        _shot(p, f"l4b-4-{'sang' if scheme == 'light' else 'toi'}-khong-chon-gi.png", full=False)
