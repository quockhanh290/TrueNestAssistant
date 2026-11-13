"""Chup man COMPARE o 390px, sang + toi, 9 trang thai. Khong dung cay san pham: chep CB1 ra thu muc tam, tha test_zz_shots.py
(chinh tep nay) vao tests/acceptance/compare cua ban chep, chay pytest voi harness cua lan nay (DB tam, may chu that, Chromium).
Usage: python shots_compare.py [--tree D:\\TrueNest\\TrueNestCB1] [--out D:\\...\\compare-shots]
Khi chay duoi pytest (ban chep), cac ham test_* ben duoi chay; khi chay truc tiep, phan __main__ la tai xe.
"""
import os, pathlib, shutil, subprocess, sys, tempfile, time

OUT = pathlib.Path(os.environ.get("SHOTS_OUT", r"D:\TrueNest\TrueNestAssistant\.coord\clientbot\compare-shots"))
STATES = ["brokers", "compare", "confirm", "detail", "loading", "empty", "network", "session", "closed"]


def _dark(p):
    p.page.add_init_script("window.Telegram.WebApp.colorScheme='dark';")


def _shoot(p, state, scheme):
    OUT.mkdir(parents=True, exist_ok=True)
    p.page.wait_for_timeout(350)
    got = p.page.evaluate("() => document.documentElement.getAttribute('data-scheme')")
    p.page.screenshot(path=str(OUT / f"{state}-{scheme}.png"))
    with open(OUT / "schemes.txt", "a", encoding="utf-8") as fh:
        fh.write(f"{state}-{scheme} data-scheme={got}\n")


def _mk(phone, scheme, **kw):
    # phone() builds the Chromium page; dark is an init script appended after the Telegram stub
    p = phone(**kw)
    if scheme == "dark":
        _dark(p)
    return p


def _states():
    return [(s, sc) for s in STATES for sc in ("light", "dark")]


# Gate scenes added later (390px, light + dark): real <img> with data: SVG photos, no network.
EXTRA = ["six-photos", "two-photos", "reason-cards", "reason-table", "detail-full"]


def _extra_states():
    return [(s, sc) for s in EXTRA for sc in ("light", "dark")]


def _svg(n):
    import base64
    hue = (n * 47) % 360
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240"><rect width="320" height="240" fill="hsl(%d,45%%,60%%)"/>'
           '<rect x="40" y="90" width="240" height="110" fill="hsl(%d,40%%,85%%)"/></svg>') % (hue, hue)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _photos(n, count=2):
    return [{"id": "p%d_%d" % (n, i), "web_url": _svg(n * 10 + i)} for i in range(count)]


def _loaded_imgs(p, selector, minimum):
    """Real check: at least `minimum` visible <img> match selector and all are complete with naturalWidth > 0."""
    js = ("(a) => { const l = [...document.querySelectorAll(a[0])].filter(e => e.getClientRects().length);"
          " return l.length >= a[1] && l.every(e => e.complete && e.naturalWidth > 0); }")
    try:
        p.page.wait_for_function(js, arg=[selector, minimum], timeout=4000)
    except Exception as exc:  # noqa: BLE001
        got = p.page.evaluate("(s) => [...document.querySelectorAll(s)].map(e => [e.complete, e.naturalWidth, e.getClientRects().length])", selector)
        raise AssertionError("img not loaded: %s %r %s" % (selector, got, str(exc)[:80])) from None
    return p.page.evaluate("(s) => document.querySelectorAll(s).length", selector)


try:
    import pytest
    from compare_harness import (BROKER_TOKEN, L, M, MAIN, NAMES, SON_TRA, T, app, broker_key, page_of, phone, rw)  # noqa: F401
except Exception as _exc:  # driver mode
    pytest = None
    if __name__ != '__main__':
        raise

if pytest:
    @pytest.mark.parametrize("state,scheme", _states())
    def test_shot(state, scheme, app, rw, phone):
        if state in ("brokers", "compare", "confirm", "detail", "loading", "network", "session", "closed"):
            rid, _, _ = rw.scene()
        if state == "empty":
            rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
        held = []
        kw = {}
        if state == "loading":
            def hold(route):
                if "/api/renter/offers/" in route.request.url:
                    held.append(route)
                    return True
                return False
            kw["hook"] = hold
        if state == "network":
            def cut(route):
                if "/api/renter/offers/" in route.request.url:
                    route.abort()
                    return True
                return False
            kw["hook"] = cut
        if state == "session":
            kw["token"] = BROKER_TOKEN
        if state == "closed":
            rw.rules.close_request_for(__import__("compare_harness").RENTER_TG, rid, rw.clock.t)
        p = _mk(phone, scheme, **kw)
        if state in ("loading", "empty", "network", "session"):
            p.open(rid, wait=False)
            p.wait({"loading": '[data-offers-state="loading"]', "empty": '[data-offers-state="empty"]',
                    "network": '[data-offers-state="network"]', "session": '[data-offers-state="session"]'}[state])
        else:
            p.open(rid)
            if state == "compare":
                p.to_view("compare")
            if state in ("confirm", "detail"):
                page = page_of(app, rid)
                if state == "confirm":
                    p.tick(broker_key(page, NAMES[L]))
                    p.tick(broker_key(page, NAMES[M]))
                    p.tap(MAIN)
                    p.wait("[data-confirm-sheet]")
                else:
                    home = page["homes"][0]["key"]
                    p.tap(f'[data-home="{home}"]')
                    p.tap("[data-home-detail]")
                    p.wait("[data-home-page]")
            if state == "closed":
                p.wait("[data-read-only]")
        _shoot(p, state, scheme)


    def _photo_home(rw, uid, price, **parsed):
        rw.named_broker(uid)
        data = {"price_vnd": price, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment"}
        data.update(parsed)
        return rw.db.create_listing(uid, status="submitted", parsed=data, raw_text="x" * 80, photos=_photos(uid * 7 + price // 1_000_000))

    @pytest.mark.parametrize("state,scheme", _extra_states())
    def test_shot_extra(state, scheme, app, rw, phone):
        from compare_harness import vn_date
        wanted = {"areas": SON_TRA, "district": "Sơn Trà"}
        if state == "six-photos":
            plan = [(1, [(9_500_000, {}), (10_500_000, {})]), (2, [(11_000_000, {})]), (3, [(12_000_000, {})]),
                    (4, [(13_000_000, {})]), (5, [(14_000_000, {})])]
        elif state == "two-photos":
            plan = [(1, [(10_000_000, {})]), (2, [(12_500_000, {})])]
        else:
            wanted.update({"move_in": vn_date(rw, 10), "pets": "allowed"})
            ok_date = vn_date(rw, 3)
            plan = [(1, [(10_000_000, {"pet_policy": "allowed", "available_from": ok_date})]),
                    (2, [(11_000_000, {"pet_policy": "ask", "available_from": ok_date})]),
                    (3, [(12_000_000, {"pet_policy": "allowed", "available_from": vn_date(rw, 25)})])]
            if state == "detail-full":
                plan = [(1, [(11_000_000, {"pet_policy": "allowed", "available_from": ok_date, "amenities": ["pool", "gym", "parking", "wifi"],
                                           "floor_number": 12, "balcony_direction": "southeast", "management_fee": 800000,
                                           "electricity_price": 3500, "water_price": 20000, "area_m2": 68, "deposit_months": 2,
                                           "bathrooms": 2, "furnishing": "full", "building_name": "Monarchy"})])]
        rid = rw.request(wanted)
        mr = rw.mr_of(rid)
        total = 0
        for uid, homes in plan:
            ids = [_photo_home(rw, uid, price, **parsed) for price, parsed in homes]
            total += len(ids)
            rw.offer(uid, mr, ids)
        p = _mk(phone, scheme)
        p.open(rid)
        page = page_of(app, rid)
        info = ""
        if state in ("six-photos", "two-photos", "reason-cards"):
            n = _loaded_imgs(p, "[data-home] img", total)
            info = "imgs=%d homes=%d" % (n, total)
            if state == "six-photos":
                assert len(page["homes"]) == 6, len(page["homes"])
            if state == "two-photos":
                assert len(page["homes"]) == 2, len(page["homes"])
        if state in ("reason-cards", "reason-table"):
            reasons = [h["fit_reason_text"] for h in page["homes"] if h["fit"] == 4]
            assert len(reasons) >= 2 and all(reasons), page["homes"]
            if state == "reason-table":
                p.to_view("compare")
                n = _loaded_imgs(p, ".offer-compare__photo", total)
                info = "imgs=%d" % n
            body = p.text()
            assert all(r in body for r in reasons), (reasons, body[:300])
            info += " reasons=%d" % len(reasons)
        if state == "detail-full":
            p.tap('[data-home="%s"]' % page["homes"][0]["key"])
            p.tap("[data-home-detail]")
            p.wait("[data-home-page]")
            n = _loaded_imgs(p, ".offer-detail__photos img", 1)
            body = p.text()
            info = "imgs=%d electric3500=%s water20000=%s fee0.8m=%s" % (n, "3500" in body, "20000" in body, any(x in body for x in ("0.8", "0,8", "800")))
        OUT.mkdir(parents=True, exist_ok=True)
        with open(OUT / "extra.txt", "a", encoding="utf-8") as fh:
            fh.write("%s-%s %s\n" % (state, scheme, info))
        _shoot(p, state, scheme)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="cmpshots_")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import run_mutations_compare as rm
    base = rm.build_base(a.tree, tmp)
    shutil.copy(os.path.abspath(__file__), os.path.join(base, "tests", "acceptance", "compare", "test_zz_shots.py"))
    out = pathlib.Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", SHOTS_OUT=str(out),
               BOT_DB_PATH=os.path.join(tmp, "shots.db"))
    env.pop("ANTHROPIC_API_KEY", None)
    t0 = time.time()
    p = subprocess.run([sys.executable, "-m", "pytest", "tests/acceptance/compare/test_zz_shots.py", "-q", "-p", "no:cacheprovider",
                        "--tb=short", "-rfE"], cwd=base, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(p.stdout[-6000:], p.stderr[-2000:], p.returncode)
    pngs = sorted(x.name for x in out.glob("*.png"))
    print("PNG %d: %s | %.0fs" % (len(pngs), ",".join(pngs), time.time() - t0))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if len(pngs) == 28 else 1)


if __name__ == "__main__":
    main()
