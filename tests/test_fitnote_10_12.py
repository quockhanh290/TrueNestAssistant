"""FITNOTE 10/12: "Khop: ..." (ghi chu tot) khong nam trong .tn-lack (do + cham than); dung mau trang thai tot + dau tich.
Canh bao giu .tn-lack, dung truoc "Khop". Code that, may chu that, du lieu API sua bang route. Chay Playwright 390x844."""
import importlib.util
import json
import urllib.request
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("v3rest_world_fitnote", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

FIT = "Khớp: hồ bơi, gym, ban công"
PET = "Căn không cho nuôi thú cưng"
OUT = ROOT / "ui" / "fitnote-2026-12-10"


def _real(world, path):
    url = "%s%s%sdemo=1&broker_id=%d" % (world.base, path.format(**world.ids), "&" if "?" in path else "?", R.BROKER)
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def patched_matches(world):
    d = _real(world, "/api/send/listings?client_id={c1}")
    base = [dict(i) for i in d["items"]]
    assert base, "can it nhat 1 can that lam mau"
    items = []
    for n in range(3):                                      # nhan ban dong that, doi id de dung 3 ca
        i = dict(base[n % len(base)], id="%s-fit%d" % (base[n % len(base)]["id"], n), matched=True, match_score=80 - n)
        items.append(i)
    for i in items:
        for k in ("warning_label", "pet_note", "over_budget_note", "floor_note", "fit_note", "sent_label_vi"):
            i.pop(k, None)
    items[0]["fit_note"] = FIT                              # chi Khop
    items[1]["fit_note"] = FIT                              # ca hai
    items[1]["pet_note"] = PET
    items[2]["pet_note"] = PET                              # chi canh bao
    d["items"] = items
    return d, [str(i["id"]) for i in items]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_matches_fit_is_good_and_warning_stays_red(world, scheme):
    d, ids = patched_matches(world)
    page, ctx = R.open_page(world, "/clients/{c1}/matches", ".v3-ml[data-id]", scheme=scheme,
                            canned={r"/api/send/listings$": d})
    try:
        def row(n):
            return page.locator('.v3-ml[data-id="%s"]' % ids[n])
        fit_only, both, warn_only = row(0), row(1), row(2)
        assert fit_only.locator(".tn-fit").count() == 1 and fit_only.locator(".tn-lack").count() == 0
        assert warn_only.locator(".tn-lack").count() == 1 and warn_only.locator(".tn-fit").count() == 0
        assert both.locator(".tn-lack").count() == 1 and both.locator(".tn-fit").count() == 1
        for r in (fit_only, both):                          # Khop khong nam trong canh bao, co dau tich
            assert r.locator(".tn-lack .tn-fit, .tn-fit .tn-lack").count() == 0
            assert FIT in r.locator(".tn-fit").inner_text() and r.locator(".tn-fit svg").count() == 1
        assert FIT not in both.locator(".tn-lack").inner_text()
        assert PET in both.locator(".tn-lack").inner_text()
        # thu tu: canh bao truoc, Khop sau (theo vi tri tren man hinh)
        by = both.evaluate("""r => { const a = r.querySelector('.tn-lack').getBoundingClientRect(), b = r.querySelector('.tn-fit').getBoundingClientRect();
                                      return {lt: a.top, ll: a.left, ft: b.top, fl: b.left}; }""")
        assert (by["lt"], by["ll"]) < (by["ft"], by["fl"]), by
        # mau: Khop = mau trang thai tot (--b-open), canh bao khac mau Khop
        cols = page.evaluate("""() => { const c = e => getComputedStyle(e).color, root = getComputedStyle(document.documentElement).getPropertyValue('--b-open').trim();
            const p = document.createElement('i'); p.style.color = root; document.body.appendChild(p);
            return {open: c(p), fit: c(document.querySelector('.tn-fit')), lack: c(document.querySelector('.tn-lack'))}; }""")
        assert cols["fit"] == cols["open"] and cols["lack"] != cols["fit"], cols
        assert page.evaluate("document.documentElement.scrollWidth") <= 390     # 390px khong tran ngang
        OUT.mkdir(exist_ok=True)
        page.screenshot(path=str(OUT / ("can-hop-voi-khach-%s.png" % ("sang" if scheme == "light" else "toi"))))
    finally:
        ctx.close()


def test_listing_clients_fit_not_in_lack(world):
    d = _real(world, "/api/listing/{l1}/clients")
    assert d["items"], d
    items = [dict(d["items"][0], id=d["items"][0]["id"] + "-%d" % n) for n in range(2)]
    for i in items:
        for k in ("fit_note", "pet_note", "pet_note_text", "over_budget_note", "floor_note"):
            i.pop(k, None)
    items[0]["fit_note"] = FIT
    items[1]["fit_note"] = FIT
    items[1]["pet_note_text"] = PET
    d["items"] = items
    page, ctx = R.open_page(world, "/listings/{l1}/clients", 'a.v3-cl[data-go^="/clients/"]',
                            canned={r"/api/listing/[^/]+/clients$": d})
    try:
        rows = page.locator("a.v3-cl")
        assert rows.nth(0).locator(".tn-fit").count() == 1 and rows.nth(0).locator(".tn-lack").count() == 0
        assert rows.nth(1).locator(".tn-lack").count() == 1 and rows.nth(1).locator(".tn-fit").count() == 1
        assert rows.nth(1).locator(".tn-lack .tn-fit").count() == 0
        order = rows.nth(1).locator(".v3-cl__l2").evaluate("e => Array.from(e.children).map(c => c.className)")
        assert order == ["tn-lack", "tn-fit"], order
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        OUT.mkdir(exist_ok=True)
        page.screenshot(path=str(OUT / "khach-phu-hop-voi-can-sang.png"))
    finally:
        ctx.close()
