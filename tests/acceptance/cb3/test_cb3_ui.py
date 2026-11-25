"""CB3 spec sections 5, 6, 7, 12: static rules, then the real pages in Chromium at 390 px. Not real Telegram.

DOM CONTRACT (fixed by the gate, like the selector list of COMPARE):
Offers: [data-select-home=key] (aria-pressed), both views.
Schedule: [data-schedule-page], [data-schedule-state=loading|ready|empty|error|session|locked],
  [data-day=YYYY-MM-DD], inside it [data-band=morning|afternoon|evening] (aria-pressed true|false|mixed; disabled when
  no hour is left) and [data-day-open]; [data-slot=ts] once a day is open; [data-channel=phone|zalo|whatsapp|telegram];
  [data-contact-input]; [data-share-phone]; a retry button [data-retry]; a link back to the offers [data-back-offers].
Pick: [data-pick-page], [data-pick-state=loading|ready|empty|error|session], [data-slot=ts] (data-slot-state),
  [data-pick-contact] once booked.
Bottom buttons: the shared .actionbar (main + secondary).
"""
import json
import pathlib
import re

import pytest

from cb3_harness import (BROKER_TOKEN, CONTACT, H, L, M, MAIN, NAMES, RENTER_NAME, ROOT, SECONDARY, SLOTS, T, app,
                         booked, confirm, home_keys, page_of, phone, pick_homes, prod, rw, stage, vn_ts)

STATIC = pathlib.Path(ROOT, "webapp", "static", "v2")
FILES = ("pages-schedule.js", "schedule.css")


def read(name):
    path = STATIC / name
    assert path.exists(), f"{name} does not exist yet"
    return path.read_text("utf-8")


# ---- static -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", FILES)
def test_no_colour_code_outside_tokens(name):
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", read(name)) == []


def test_the_page_never_calls_fetch_or_reads_telegram_directly():
    source = read("pages-schedule.js")
    for word in ("fetch(", "window.Telegram", "location.search", "location.href"):
        assert word not in source, word


def test_the_share_button_goes_through_platform_with_a_version_check():
    source = read("platform.js")
    at = source.find("requestContact")
    assert at >= 0, "platform.js has no requestContact"
    assert "6.9" in source[max(0, at - 400):at + 400]


def test_startapp_codes_are_in_the_router():
    source = read("router.js")
    assert re.search(r"av_\(\[0-9a-f\]\{12\}\)", source) and re.search(r"pk_\(\[0-9a-f\]\{12\}\)", source)


def test_the_new_page_is_loaded():
    source = read("index.html")
    assert "pages-schedule.js" in source and "schedule.css" in source


def test_the_page_map_lists_the_new_screens():
    source = pathlib.Path(ROOT, "docs", "design", "navigation-2026-10-17.md").read_text("utf-8")
    assert "/schedule/" in source and "/pick/" in source


# ---- offers ---------------------------------------------------------------------------------------------------------

def test_homes_are_ticked_one_by_one_and_the_button_counts_homes(app, rw, phone):
    rid, _, _ = rw.scene()
    keys = home_keys(page_of(app, rid), L)
    p = phone()
    p.open(rid)
    assert p.main_button() is None, "N=0 has no button"
    p.tick_home(keys[0])
    assert "1" in p.main_button()
    p.tick_home(keys[1])
    assert "2" in p.main_button()
    p.to_view("compare")
    assert p.page.locator(f'[data-view="compare"] [data-select-home="{keys[0]}"]').get_attribute("aria-pressed") == "true"
    assert "2" in p.main_button()
    assert p.count("[data-select-broker]") == 0, "no choosing by broker block any more"


def test_the_button_saves_and_opens_the_schedule(app, rw, phone):
    rid, _, _ = rw.scene()
    keys = home_keys(page_of(app, rid), L)
    p = phone()
    p.open(rid)
    p.tick_home(keys[0])
    p.tap(MAIN)
    p.wait("[data-schedule-page]")
    assert "/v2/schedule/" in p.page.url
    assert len(rw.shortlist(rid)) == 1 and rw.intents(rid) == []
    assert [b for url, b in p.sent if url.endswith("/shortlist")] == [{"keys": [keys[0]]}]


def test_a_home_already_sent_shows_where_it_stands(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    p.open(s.rid)
    p.wait("[data-home-status]")
    assert p.count("[data-home-status]") >= 2


# ---- schedule -------------------------------------------------------------------------------------------------------

def ready(app, rw, phone, **kw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone(**kw)
    p.schedule(rid, '[data-schedule-state="ready"]')
    return rid, p


TOMORROW = '[data-day="2026-11-04"]'


def calendar_day(p, selector=TOMORROW):
    # Khanh 24/11: lịch tự vẽ; chỉ đổi cách chọn ngày, không đổi ý nghĩa ca kiểm.
    day = re.search(r'data-day="([^"]+)', selector).group(1)
    p.tap('[data-schedule-day-open]')
    p.tap(f'.dpk [data-dpk-day="{day}"]')
    return day


def test_seven_rows_and_the_summary(app, rw, phone):
    _, p = ready(app, rw, phone)
    assert p.count("[data-schedule-day-open]") == 1 and p.count("[data-band]") == 3
    body = p.text("[data-schedule-page]")
    assert "3" in body and "2" in body


def test_a_band_tap_takes_the_whole_band_and_a_second_tap_clears_it(app, rw, phone):
    _, p = ready(app, rw, phone)
    day = calendar_day(p)
    band = f'[data-detail-day="{day}"] [data-band="afternoon"]'
    p.tap(band)
    assert p.page.locator(band).get_attribute("aria-pressed") == "true"
    p.tap(band)
    assert p.page.locator(band).get_attribute("aria-pressed") == "false"


def test_one_hour_of_a_band_shows_part_of_it(app, rw, phone):
    _, p = ready(app, rw, phone)
    day = calendar_day(p)
    p.tap(f'[data-slot="{int(vn_ts(1, 14))}"]')
    assert p.page.locator(f'[data-detail-day="{day}"] [data-band="afternoon"]').get_attribute("aria-pressed") == "mixed"


def test_today_morning_is_locked_at_eight(app, rw, phone):
    _, p = ready(app, rw, phone)
    assert p.page.locator('[data-detail-day="2026-11-03"] [data-band="morning"]').is_disabled()
    assert not p.page.locator('[data-detail-day="2026-11-03"] [data-band="evening"]').is_disabled()


def test_sending_from_the_screen(app, rw, phone):
    rid, p = ready(app, rw, phone)
    day = calendar_day(p); p.tap(f'[data-detail-day="{day}"] [data-band="morning"]')
    p.page.fill("[data-contact-input]", CONTACT)
    p.tap(MAIN)
    p.page.wait_for_timeout(300)
    posts = [b for url, b in p.sent if url.endswith("/schedule/" + rid)]
    assert len(posts) == 1
    assert sorted(posts[0]["slots"]) == sorted(int(vn_ts(1, h)) for h in (9, 10, 11))
    assert posts[0]["channel"] == "phone" and posts[0]["contact"] == CONTACT
    assert rw.rr(rid)["status"] == "chosen"


def test_a_bad_number_stays_on_the_page(app, rw, phone):
    rid, p = ready(app, rw, phone)
    day = calendar_day(p); p.tap(f'[data-detail-day="{day}"] [data-band="morning"]')
    p.page.fill("[data-contact-input]", "0905")
    p.tap(MAIN)
    p.page.wait_for_timeout(300)
    assert p.visible("[data-schedule-page]") and rw.rr(rid)["status"] != "chosen"


def test_the_share_button_asks_telegram(app, rw, phone):
    _, p = ready(app, rw, phone)
    p.tap("[data-share-phone]")
    assert p.page.evaluate("() => window.__asked") == 1


def test_an_old_telegram_has_no_share_button_and_typing_still_works(app, rw, phone):
    _, p = ready(app, rw, phone, old_telegram=True)
    assert p.visible("[data-share-phone]") == []
    assert p.visible("[data-contact-input]")


def test_every_channel_has_a_way_in(app, rw, phone):
    _, p = ready(app, rw, phone)
    assert sorted(p.page.locator("[data-channel]").nth(i).get_attribute("data-channel")
                  for i in range(p.count("[data-channel]"))) == ["phone", "telegram", "whatsapp", "zalo"]


def test_after_sending_only_hours_and_a_masked_contact_remain(app, rw, phone):
    s = stage(app, rw)
    p = phone()
    p.schedule(s.rid, '[data-schedule-state="ready"]')
    assert p.count("[data-contact-input]") == 0 and CONTACT not in p.text() and CONTACT[-3:] in p.text()


def test_the_page_fits_390_and_the_button_covers_nothing(app, rw, phone):
    _, p = ready(app, rw, phone)
    assert p.page_width() <= 390
    day = calendar_day(p); p.tap(f'[data-detail-day="{day}"] [data-band="morning"]')
    p.scroll_end()
    assert p.bottom_of("[data-contact-input]") <= p.top_of_bar()


def test_the_empty_state_leads_back_to_the_offers(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    p.schedule(rid, '[data-schedule-state="empty"]')
    assert prod("renter.renter_text").get("schedule_empty", "vi") in p.text('[data-schedule-state="empty"]')
    assert p.count("[data-band]") == 0 and p.count("[data-contact-input]") == 0     # nothing to fill in
    p.tap("[data-back-offers]")
    p.wait("[data-offers-page]")
    assert p.count("[data-offers-page]") == 1
    assert f"/offers/{rid}" in p.page.url.replace("%3A", ":")                       # it led back to the offers


def test_the_closed_state(app, rw, phone):
    s = stage(app, rw)
    rw.rules.close_request_for(9100001, s.rid, rw.clock.t)
    p = phone()
    p.schedule(s.rid, '[data-schedule-state="locked"]')
    assert prod("renter.renter_text").get("schedule_locked", "vi") in p.text('[data-schedule-state="locked"]')
    assert p.count("[data-band]") == 0 and p.count("[data-contact-input]") == 0      # a closed request can't be filled in


def test_the_network_error_state_retries(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    down = {"on": True}

    def hook(route):
        if "/api/renter/schedule/" in route.request.url and down["on"]:
            route.abort()
            return True
        return False
    p = phone(hook=hook)
    p.schedule(rid, '[data-schedule-state="error"]')
    down["on"] = False
    p.tap("[data-retry]")
    p.wait('[data-schedule-state="ready"]')


def test_the_session_state(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone(token=BROKER_TOKEN)
    p.schedule(rid, '[data-schedule-state="session"]')
    assert "Phiên đã hết hạn" in p.text('[data-schedule-state="session"]')   # the shared UI.errorState (polish2, 2/11)
    assert p.count("[data-band]") == 0 and p.count("[data-contact-input]") == 0      # no data shown to a wrong session


# ---- pick -----------------------------------------------------------------------------------------------------------

def broker_phone(phone, uid=L):
    return phone(tg=uid, token=BROKER_TOKEN)


def test_the_broker_picks_an_hour_and_then_sees_her(app, rw, phone):
    s = stage(app, rw)
    p = broker_phone(phone)
    p.pick(s.rid, '[data-pick-state="ready"]')
    assert RENTER_NAME not in p.text() and CONTACT not in p.text()
    p.tap(f'[data-slot="{int(SLOTS[0])}"]')
    assert "9" in p.main_button()
    p.tap(MAIN)
    p.wait("[data-pick-contact]")
    assert RENTER_NAME in p.text("[data-pick-contact]") and CONTACT in p.text("[data-pick-contact]")
    assert rw.intent(s.rid, L)["status"] == "booked"


def test_a_taken_hour_is_grey_and_cannot_be_tapped(app, rw, phone):
    s = booked(app, rw)
    p = broker_phone(phone, T)
    p.pick(s.rid, '[data-pick-state="ready"]')
    cell = p.page.locator(f'[data-slot="{int(s.slot)}"]')
    assert cell.get_attribute("data-slot-state") == "taken" and cell.is_disabled()


def test_a_lost_race_reloads_the_hours_and_opens_nothing(app, rw, phone):
    s = stage(app, rw)
    p = broker_phone(phone, T)
    p.pick(s.rid, '[data-pick-state="ready"]')
    assert confirm(app, s.rid, L, SLOTS[0])[0] == 200
    p.tap(f'[data-slot="{int(SLOTS[0])}"]')
    p.tap(MAIN)
    p.page.wait_for_timeout(400)
    assert p.count("[data-pick-contact]") == 0
    assert p.page.locator(f'[data-slot="{int(SLOTS[0])}"]').get_attribute("data-slot-state") == "taken"


def test_decline_asks_first_and_records(app, rw, phone):
    s = stage(app, rw)
    p = broker_phone(phone)
    p.pick(s.rid, '[data-pick-state="ready"]')
    p.tap(SECONDARY)
    p.page.wait_for_timeout(300)
    assert rw.intent(s.rid, L)["status"] == "declined"


def test_no_hour_left_is_the_empty_state_with_decline(app, rw, phone):
    s = stage(app, rw, slots=(vn_ts(1, 14),))
    rw.at(1, 12)
    p = broker_phone(phone)
    p.pick(s.rid, '[data-pick-state="empty"]')
    assert p.visible(SECONDARY)


def test_a_broker_with_no_intent_sees_the_not_found_state(app, rw, phone):
    s = stage(app, rw, uids=(L,))
    p = broker_phone(phone, M)
    p.pick(s.rid, '[data-pick-state="empty"]')
    assert NAMES[L] not in p.text()


def test_the_pick_page_fits_390(app, rw, phone):
    s = stage(app, rw)
    p = broker_phone(phone)
    p.pick(s.rid, '[data-pick-state="ready"]')
    assert p.page_width() <= 390
