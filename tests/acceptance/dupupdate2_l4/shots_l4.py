"""DUPUPDATE2-L4: the four 390px screenshots of the mock (not collected by the suites: the name has no test_ prefix).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupupdate2_l4/shots_l4.py -q -p no:cacheprovider

Real mini app on a temporary SQLite (the Harness), real Nhà Tốt ads (same data as test_l4_page.py); the PNGs go
to D:/TrueNest/handoff-2026-11-17/dupupdate2-L4-shots/ (override with L4_SHOTS_DIR).
"""
import os
from pathlib import Path

import test_l4_page as t
from test_l4_page import h, pages  # noqa: F401  (fixtures)

OUT = Path(os.environ.get("L4_SHOTS_DIR", r"D:\TrueNest\handoff-2026-11-17\dupupdate2-L4-shots"))


def _scheme(p, scheme):
    p.m.page.add_init_script("window.Telegram && window.Telegram.WebApp && "
                             f"(window.Telegram.WebApp.colorScheme = '{scheme}');")


def fresh(pages, old=None):
    if old is not None:
        old.close()
        old.close = lambda: None
    return pages()


def _shot(p, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p.m.page.wait_for_timeout(300)
    p.m.page.screenshot(path=str(OUT / name))


def test_shots(h, pages):
    from db import listing_dupupdate as dupupdate
    _old, _new, token = t.question(t.PAIR_D)
    p = None
    for scheme, name in (("light", "1-sang-chon-het.png"), ("dark", "2-toi-chon-het.png")):
        p = fresh(pages, p)
        _scheme(p, scheme)
        t.open_screen(p, token)
        _shot(p, name)
    p = fresh(pages, p)
    _scheme(p, "light")
    t.open_screen(p, token)
    p.m.tap('[data-dupu-field="price_vnd"]', "untick the price")
    _shot(p, "3-sang-bo-chon-gia.png")
    old_parsed = t.parsed_of(t.PAIR_A[0])
    old_id = t.seed(t.PAIR_A[0], "sq", parsed=old_parsed)
    new_id = t.seed(t.PAIR_A[1], "sn", parsed=dict(old_parsed))
    token2 = dupupdate.create_duplicate_hold_once(t.ME, new_id, [old_id])["token"]
    p = fresh(pages, p)
    _scheme(p, "light")
    t.open_screen(p, token2)
    _shot(p, "4-sang-chi-co-anh-moi.png")
    p = fresh(pages, p)
    _scheme(p, "dark")
    t.open_screen(p, token)
    p.m.tap("[data-dupu-all]", "untick all")
    _shot(p, "5-toi-bo-chon-het.png")
