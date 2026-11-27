"""Harness for the v3 "Lich ranh" acceptance (Opus, 25/11/2026). Spec: docs/specs/v3-schedule-2026-11-25.md.

ACCEPTANCE FILES (rule R21): Codex must not edit, rename, skip or xfail anything in this folder; make the tests pass by
changing product code only. If a test looks wrong, stop and report it.

Worlds, server and phone come from the CB3 / RENTERUI4 harness: temp SQLite, real threaded HTTP server, server clock fixed
Tue 03/11/2026 08:00 Vietnam time, real mini app in headless Chromium 390x844 with a fake Telegram.WebApp.
At 08:00 the hours 09-11 of 03/11 are `too_soon` (4 hour rule) and 13:00 onward is free.
"""
import json
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("renterui4", "cb3", "compare"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rui4_harness import L, MAIN, RENTER_TG, T, app, phone, pick_homes, rw  # noqa: E402,F401
from cb3_harness import SCHED, vn_ts  # noqa: E402,F401

ROOT = _ACC.parent.parent
V3 = ROOT / "webapp" / "static" / "v3"
PAGE_JS = V3 / "pages-schedule3.js"
PAGE_CSS = V3 / "schedule3.css"
INDEX = V3 / "index.html"

READY = '[data-schedule3][data-schedule-state="ready"]'
STATE = '[data-schedule3][data-schedule-state="{}"]'
DAY0, DAY1 = "2026-11-03", "2026-11-04"          # Tue (server "today"), Wed
DARK = "(() => { window.Telegram.WebApp.colorScheme = 'dark'; })();"

# spec §5: exact vi copy (from the approved mock ui/mock-v3-schedule-2026-11-25/schedule.html)
VI = {
    "s3_heading": "Bạn rảnh lúc nào?",
    "s3_sub": "Chọn mọi giờ bạn rảnh. Môi giới sẽ chốt một giờ.",
    "s3_sum_title": "giờ rảnh đã chọn",
    "s3_day_caption": "Ngày xem · còn {n} ngày có giờ",
    "s3_band_all": "Cả buổi",
    "s3_band_none": "Hết giờ",
    "s3_homes_title": "Căn sẽ xem",
    "s3_contact_title": "Môi giới liên hệ bạn qua",
    "s3_channel_phone": "Điện thoại",
    "s3_use_tg_phone": "Dùng số Telegram",
    "s3_send_none": "Chọn ít nhất 1 giờ để gửi",
    "s3_send_n": "Gửi {n} giờ rảnh",            # Khanh 26/11: "giờ rảnh" like the rest of the screen, not "khung"
    "s3_picked_title": "Giờ đã chọn",
    "s3_done": "Xong",
    "s3_sheet_title": "Chọn ngày xem",
    "s3_sheet_hint": "Chỉ mở những ngày còn giờ xem được.",
    "s3_leg_open": "Còn giờ xem",
    "s3_leg_mark": "Có giờ đã chọn",
    "s3_noslots_title": "Không còn giờ nào chọn được",
    "s3_nohome_title": "Chưa có căn nào để đặt lịch",
    "s3_error_title": "Không tải được lịch xem",
    "s3_session_title": "Phiên đã hết hạn",
}
EN = {"s3_heading": "When are you free?", "s3_send_none": "Pick at least 1 hour to send"}
S3_KEYS = (
    "s3_heading s3_sub s3_loading_sub s3_sum_title s3_sum_title_days s3_days_one s3_days_many s3_hours_one s3_hours_many "
    "s3_day_caption s3_band_range s3_band_all s3_band_none s3_homes_title s3_homes_meta s3_contact_title s3_channel_phone "
    "s3_use_tg_phone s3_send_none s3_send_n s3_picked_title s3_picked_hint s3_done s3_sheet_title s3_sheet_hint "
    "s3_leg_open s3_leg_mark s3_noslots_title s3_noslots_body s3_nohome_title s3_nohome_body s3_error_title "
    "s3_error_body s3_session_title s3_session_body").split()


def schedule_api(app, rid):
    status, body = app.call("GET", SCHED + rid, uid=RENTER_TG)
    assert status == 200, (status, body)
    return body


def free_days(body):
    """ISO days (Vietnam) that hold at least one free slot, from the API answer."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    vn = ZoneInfo("Asia/Ho_Chi_Minh")
    return sorted({dt.datetime.fromtimestamp(s["slot_at"], vn).date().isoformat()
                   for s in body["slots"] if s["state"] == "free"})


def state_of(body, ts):
    found = [s["state"] for s in body["slots"] if int(s["slot_at"]) == int(ts)]
    assert found, f"slot {ts} not in the schedule answer"
    return found[0]


def ready(app, rw, phone, lang="vi", dark=False, **kw):
    """Renter of sample D liked the homes of L and T; open /v3/schedule/<rid> and wait for the ready state."""
    rid, _, _ = rw.scene(lang=lang)
    pick_homes(app, rid, L, T)
    # the app sends the Telegram language as X-App-Lang and the server lets it win (renter_rules.preferred_language,
    # api2.js request headers), so an English renter has Telegram in English too
    kw.setdefault("lang", lang)
    p = phone(**kw)
    if dark:
        p.page.add_init_script(DARK)
    p.go("/v3/schedule/" + rid, READY)
    return rid, p


def slot_sel(ts):
    return f'[data-slot="{int(ts)}"]'


def pressed(p, selector):
    return p.page.locator(selector).first.get_attribute("aria-pressed")


def main_disabled(p):
    shown = p.visible(MAIN)
    assert len(shown) == 1, f"expected one bottom button, saw {len(shown)}"
    return p.page.locator(MAIN).nth(shown[0]).is_disabled()


def schedule_posts(p, rid):
    return [body for url, body in p.sent if url.endswith(SCHED + rid)]


def rewrite_hook(mutate):
    """Phone hook: GET /api/renter/schedule/<id> answered with the real body passed through `mutate(body)`."""
    def hook(route):
        req = route.request
        if req.method != "GET" or "/api/renter/schedule/" not in req.url:
            return False
        resp = route.fetch()
        body = resp.json()
        mutate(body)
        route.fulfill(status=resp.status, content_type="application/json", body=json.dumps(body))
        return True
    return hook
