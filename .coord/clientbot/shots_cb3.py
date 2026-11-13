"""Chup CB3 o 390px sang/toi tren DB va cay tam; khong dung port 8765.

Anh: /v2/schedule va /v2/pick o loading, empty, network error, 401, normal;
schedule voi contact dang focus va viewport bi thu gon nhu khi ban phim mo; trang
compare voi cac can da tick. Moi canh co light + dark (24 PNG).

Usage: python shots_cb3.py [--tree D:\\TrueNest\\TrueNestCB1] [--out DIR]
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time


HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(os.environ.get("SHOTS_OUT", str(HERE / "cb3-shots")))
PAGES = ("schedule", "pick")
STATES = ("loading", "empty", "network", "401", "normal")
EXPECTED = tuple("%s-%s-%s.png" % (page, state, scheme)
                 for page in PAGES for state in STATES for scheme in ("light", "dark")) + tuple(
    "%s-%s.png" % (state, scheme) for state in ("schedule-keyboard-open", "compare-ticked-homes")
    for scheme in ("light", "dark"))


def _dark(phone):
    phone.page.add_init_script("window.Telegram.WebApp.colorScheme='dark';")


def _make(factory, scheme, **kwargs):
    phone = factory(**kwargs)
    if scheme == "dark":
        _dark(phone)
    return phone


def _shoot(phone, name):
    OUT.mkdir(parents=True, exist_ok=True)
    phone.page.wait_for_timeout(300)
    phone.page.screenshot(path=str(OUT / (name + ".png")))
    scheme = phone.page.evaluate("() => document.documentElement.getAttribute('data-scheme')")
    with (OUT / "manifest.txt").open("a", encoding="utf-8") as stream:
        stream.write("%s.png data-scheme=%s viewport=%sx%s focus=%s\n" % (
            name, scheme, phone.page.viewport_size["width"], phone.page.viewport_size["height"],
            phone.page.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-contact-input') !== null")))


try:
    import pytest
    from cb3_harness import (BROKER_TOKEN, CONTACT, L, SALE_TOKEN, SLOTS, app, page_of, phone,
                             pick_homes, rw, stage, vn_ts)  # noqa: F401
except Exception:
    pytest = None
    if __name__ != "__main__":
        raise


if pytest:
    @pytest.mark.parametrize("page,state,scheme", [(p, s, c) for p in PAGES for s in STATES for c in ("light", "dark")])
    def test_shot_page_state(page, state, scheme, app, rw, phone):
        held = []
        route_fragment = "/api/renter/schedule/" if page == "schedule" else "/api/renter-viewing/"

        def hold(route):
            if route_fragment in route.request.url:
                held.append(route)
                return True
            return False

        def cut(route):
            if route_fragment in route.request.url:
                route.abort()
                return True
            return False

        hook = hold if state == "loading" else cut if state == "network" else None
        if page == "schedule":
            rid, _, _ = rw.scene()
            if state != "empty":
                pick_homes(app, rid, L)
            token = BROKER_TOKEN if state == "401" else SALE_TOKEN
            p = _make(phone, scheme, token=token, hook=hook)
            selector = {"loading": "loading", "empty": "empty", "network": "error",
                        "401": "session", "normal": "ready"}[state]
            p.schedule(rid, '[data-schedule-state="%s"]' % selector)
        else:
            if state == "empty":
                staged = stage(app, rw, slots=(vn_ts(1, 14),))
                rw.at(1, 12)
            else:
                staged = stage(app, rw)
            token = SALE_TOKEN if state == "401" else BROKER_TOKEN
            p = _make(phone, scheme, tg=L, token=token, hook=hook)
            selector = {"loading": "loading", "empty": "empty", "network": "error",
                        "401": "session", "normal": "ready"}[state]
            p.pick(staged.rid, '[data-pick-state="%s"]' % selector)
        _shoot(p, "%s-%s-%s" % (page, state, scheme))


    @pytest.mark.parametrize("scheme", ("light", "dark"))
    def test_shot_keyboard_open(scheme, app, rw, phone):
        rid, _, _ = rw.scene()
        pick_homes(app, rid, L)
        p = _make(phone, scheme)
        p.schedule(rid, '[data-schedule-state="ready"]')
        p.page.fill("[data-contact-input]", CONTACT)
        p.page.locator("[data-contact-input]").focus()
        # Chromium headless cannot paint the OS keyboard. Its 520px visible viewport is
        # the deterministic equivalent of a 844px phone with the keyboard occupying the bottom.
        p.page.set_viewport_size({"width": 390, "height": 520})
        _shoot(p, "schedule-keyboard-open-%s" % scheme)


    @pytest.mark.parametrize("scheme", ("light", "dark"))
    def test_shot_compare_ticked_homes(scheme, app, rw, phone):
        rid, _, _ = rw.scene()
        p = _make(phone, scheme)
        p.open(rid)
        homes = page_of(app, rid)["homes"][:2]
        assert len(homes) == 2
        for home in homes:
            p.tick_home(home["key"])
        p.to_view("compare")
        _shoot(p, "compare-ticked-homes-%s" % scheme)


def main():
    parser = argparse.ArgumentParser(description="Chup 24 canh CB3 390px light/dark tren ban sao tam.")
    parser.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    tmp = tempfile.mkdtemp(prefix="cb3shots_")
    out = pathlib.Path(args.out).resolve()
    started = time.time()
    try:
        sys.path.insert(0, str(HERE))
        import run_mutations_cb3 as mutations
        base = pathlib.Path(mutations.build_base(args.tree, tmp))
        test_file = base / "tests" / "acceptance" / "cb3" / "test_zz_shots_cb3.py"
        shutil.copy(pathlib.Path(__file__).resolve(), test_file)
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
                   SHOTS_OUT=str(out), BOT_DB_PATH=str(pathlib.Path(tmp) / "shots.db"))
        env.pop("ANTHROPIC_API_KEY", None)
        proc = subprocess.run([sys.executable, "-m", "pytest", "tests/acceptance/cb3/test_zz_shots_cb3.py",
                               "-q", "-p", "no:cacheprovider", "--tb=short", "-rfE"],
                              cwd=base, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=1800)
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(proc.stdout[-8000:])
        if proc.stderr:
            print(proc.stderr[-2000:])
        present = {p.name for p in out.glob("*.png")}
        missing = [name for name in EXPECTED if name not in present]
        extra = sorted(present - set(EXPECTED))
        print("OUTPUT %s" % out)
        print("PNG %d/%d | %.0fs" % (len(present), len(EXPECTED), time.time() - started))
        if missing:
            print("KHONG CHUP DUOC %d anh:" % len(missing))
            for name in missing:
                print("  " + name)
        else:
            print("KHONG CHUP DUOC 0 anh")
        if extra:
            print("ANH NGOAI DU KIEN: " + ", ".join(extra))
        return 0 if not missing and proc.returncode == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
