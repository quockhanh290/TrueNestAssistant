"""Shared harness for SLANG2 acceptance (Opus round 0, 09/11/2026; R21: Codex must not edit).

Spec: _spec_slang2.md at the worktree root. Reuses the SLANG harness (tests/acceptance/slang/
slang_harness.py -> RENTERUI1 rui_harness: real webapp/server.py route, temporary DB per test,
never broker_bot.db, AI translator replaced by a local fake).

What is pinned (owner 09/11): the money, place-name and count words a tenant reads on /s/ in
en/ko/zh/ru. Never markup or layout (another round is reshaping /s/): every check reads the
visible text of the whole page, so a price split over several spans still reads as one string.
"""
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_SLANG = _HERE.parent / "slang"
if str(_SLANG) not in sys.path:
    sys.path.insert(0, str(_SLANG))

import slang_harness as S  # noqa: E402
from slang_harness import (FULL, FOREIGN, LANGS, Harness, dom, get, listing,  # noqa: E402,F401
                           no_network, set_vn_clock, setup_broker, tenant_strings)
import rui_harness as R  # noqa: E402

# Accented place names in the world, and how a foreign page must write them (owner 30/10 + 09/11:
# the same folding the foreign post uses, db.post_lang.fold_place_name).
PLACES = {"Sơn Trà": "Son Tra", "Hải Châu": "Hai Chau", "Ngũ Hành Sơn": "Ngu Hanh Son",
          "Mân Thái": "Man Thai"}
ACCENTED_BUILDING = "Ánh Dương Mới Tower"   # not in the building catalogue: stored as typed
FOLDED_BUILDING = "Anh Duong Moi Tower"


def build_world(h):
    """Five listings on one page (list + 5 details + compare) and a one-listing page.

    a 12.5M  Sơn Trà, building plain ASCII, deposit 2, min lease 6, fees 3,500 / 15,000 / 500,000
    b 14M    whole millions
    c 60M    accented building in Ngũ Hành Sơn (ko/zh grouping of a 4-digit 만/万 value)
    d 3M     no building (title = type + district), Hải Châu, deposit 1, min lease 5
    e 9.5M   decimal below 10M
    """
    a = listing("Azura Gold", price=12_500_000, **FULL)
    b = listing("Monarchy Sky", price=14_000_000, **FULL)
    c = listing(ACCENTED_BUILDING, price=60_000_000, **dict(FULL, district="Ngũ Hành Sơn"))
    d = listing("", price=3_000_000,
                **dict(FULL, district="Hải Châu", deposit_months=1, min_lease_months=5))
    e = listing("Villa Nine", price=9_500_000, **FULL)
    for i in range(8):                      # market comparables, as in SLANG
        R.listing(f"Comp{i}", price=11_000_000 + i * 600_000)
    tokens = {"multi": R.share_page([a, b, c, d, e]), "single": R.share_page([a])}
    return {"tokens": tokens, "ids": dict(a=a, b=b, c=c, d=d, e=e)}


def page(world, state, lang):
    status, html = get(world["tokens"][state], lang)
    assert status == 200, status
    assert f'<html lang="{lang}"' in html, "page not rendered in the requested language"
    return html


def text(html):
    """Visible text of the whole page, whitespace collapsed to one space."""
    return dom(html).text()


def compact(html):
    """Visible text with every whitespace removed (incl. NBSP / thin spaces): a price split over
    spans ('12.5' 'M ₫' '/month') reads '12.5M₫/month' whatever the markup."""
    return re.sub(r"\s+", "", text(html))


def tenant_read(html):
    """Visible text plus the attributes a tenant reads (alt, aria-label, title, data-m-*)."""
    return " | ".join(s for _, s in tenant_strings(html))
