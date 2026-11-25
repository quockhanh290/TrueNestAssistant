"""Shots 390x844 of the v3 Lich ranh screen, light + dark, each next to its approved mock (not a test: run explicitly).

  $env:BOT_DB_PATH = "$env:TEMP\\s3_shoot.db"; python -m pytest tests/acceptance/v3_schedule_2026_11_25/shoot_s3.py -q
Output: $S3_SHOTS (default .coord/v3-schedule-2026-11-25/shots): <name>-<scheme>.png and pair-<name>-<scheme>.png
(mock left, app right). Mocks from $S3_MOCKS (default D:/TrueNest/ui-archive/mock-v3-schedule-2026-11-25).
"""
import json
import os
import pathlib

import pytest

from s3_harness import (DARK, L, ROOT, STATE, T, app, phone, pick_homes, ready, rewrite_hook, rw,  # noqa: F401
                        slot_sel, vn_ts)

OUT = pathlib.Path(os.environ.get("S3_SHOTS") or ROOT / ".coord" / "v3-schedule-2026-11-25" / "shots")
MOCKS = pathlib.Path(os.environ.get("S3_MOCKS") or "D:/TrueNest/ui-archive/mock-v3-schedule-2026-11-25")
MOCK_OF = {"01-chinh": "01-chinh", "01b-cuon-xuong": "01b-chinh-cuon-xuong", "02-sheet-ngay": "02-chot-sheet-chon-ngay",
           "03-tom-tat": "03-chot-tom-tat", "03-danh-sach": "03-chot-danh-sach", "04-dang-tai": "04-dang-tai",
           "05-het-gio": "05-rong-het-gio", "05b-chua-co-can": "05b-rong-chua-co-can", "06-loi-mang": "06-loi-mang",
           "07-het-phien": "07-het-phien"}
SCHEMES = {"light": "sang", "dark": "toi"}
SCHED = "/api/renter/schedule/"


def _pair(name, scheme):
    from PIL import Image
    app_png = OUT / f"{name}-{scheme}.png"
    mock_png = MOCKS / f"{MOCK_OF[name]}-{SCHEMES[scheme]}.png"
    if not mock_png.is_file():
        return
    a, m = Image.open(app_png), Image.open(mock_png)
    gap = 16
    out = Image.new("RGB", (m.width + gap + a.width, max(m.height, a.height)), (128, 128, 128))
    out.paste(m, (0, 0))
    out.paste(a, (m.width + gap, 0))
    out.save(OUT / f"pair-{name}-{scheme}.png")


def _shot(p, name, scheme):
    OUT.mkdir(parents=True, exist_ok=True)
    p.page.wait_for_timeout(350)
    p.page.screenshot(path=str(OUT / f"{name}-{scheme}.png"))
    _pair(name, scheme)


def _phone(phone, dark, **kw):
    p = phone(**kw)
    if dark:
        p.page.add_init_script(DARK)
    return p


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_ready_flow(app, rw, phone, scheme):
    rid, p = ready(app, rw, phone, dark=scheme == "dark")
    _shot(p, "01-chinh", scheme)
    p.scroll_end()
    p.page.evaluate("() => { const m = document.querySelector('[data-schedule3]'); let e = m; "
                    "while (e) { if (e.scrollHeight > e.clientHeight + 4) e.scrollTop = 1e7; e = e.parentElement; } "
                    "window.scrollTo(0, 1e7); }")
    _shot(p, "01b-cuon-xuong", scheme)
    p.page.evaluate("() => { document.querySelectorAll('*').forEach(e => { if (e.scrollTop) e.scrollTop = 0; }); window.scrollTo(0, 0); }")
    p.tap(slot_sel(vn_ts(0, 15)))
    p.tap(slot_sel(vn_ts(0, 18)))
    p.tap("[data-s3-day-open]")
    p.wait(".dpk[data-dpk]")
    p.tap('.dpk [data-dpk-day="2026-11-04"]')
    p.wait('[data-detail-day="2026-11-04"]')
    p.tap(slot_sel(vn_ts(1, 9)))
    p.tap("[data-s3-day-open]")
    p.wait(".dpk[data-dpk]")
    p.tap('.dpk [data-dpk-day="2026-11-03"]')
    p.wait('[data-detail-day="2026-11-03"]')
    _shot(p, "03-tom-tat", scheme)
    p.tap("[data-s3-day-open]")
    p.wait(".dpk[data-dpk]")
    _shot(p, "02-sheet-ngay", scheme)
    p.page.keyboard.press("Escape")
    p.wait(".dpk[data-dpk]", state="detached")
    p.tap("[data-s3-sum]")
    p.wait("[data-s3-picked-sheet]")
    _shot(p, "03-danh-sach", scheme)


def _liked(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    return rid


def _fail(status):
    def hook(route):
        if route.request.method == "GET" and SCHED in route.request.url:
            route.fulfill(status=status, content_type="application/json", body=json.dumps({"error": "x"}))
            return True
        return False
    return hook


def _none_free(body):
    for s in body["slots"]:
        s["state"], s["selected"] = "too_soon", False


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name,state", [("04-dang-tai", "loading"), ("05-het-gio", "noslots"), ("05b-chua-co-can", "empty"),
                                        ("06-loi-mang", "error"), ("07-het-phien", "session")])
def test_shoot_states(app, rw, phone, scheme, name, state):
    hooks = {"loading": lambda r: r.request.method == "GET" and SCHED in r.request.url,
             "noslots": rewrite_hook(_none_free), "error": _fail(503), "session": _fail(401)}
    if state == "empty":
        rid, _, _ = rw.scene()
    else:
        rid = _liked(app, rw)
    p = _phone(phone, scheme == "dark", hook=hooks.get(state))
    p.go("/v3/schedule/" + rid, STATE.format(state))
    _shot(p, name, scheme)
