"""v3 Lich ranh: the home rows read "<district> · <agent>" like the approved mock ("Sơn Trà · Linh Trần") (Opus, 26/11).
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it; change product code only.

API: every item of homes[] in GET /api/renter/schedule/<id> carries "district": the listing's parsed district passed
through renter_rules.place_label(value, lang) (the same label the Offers screen uses), or null when the listing has none.
Screen: the second line of a home row is "<district> · <broker_name>", or just "<broker_name>" when district is null.
Fixture homes of L and T are in Sơn Trà (compare_harness).
"""
import pytest

from s3_harness import L, T, app, phone, pick_homes, ready, rewrite_hook, rw, schedule_api  # noqa: F401


def _label(value, lang):
    from renter import renter_rules
    return renter_rules.place_label(value, lang)


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_api_homes_carry_the_district_label(app, rw, lang):
    # one world per language: a renter holds only one open request (renter_already_has_open_request)
    rid, _, _ = rw.scene(lang=lang)
    pick_homes(app, rid, L, T)
    homes = schedule_api(app, rid)["homes"]
    assert homes and all(h.get("district") == _label("Sơn Trà", lang) for h in homes), \
        [(h.get("title"), h.get("district")) for h in homes]


def test_home_row_reads_district_then_agent(app, rw, phone):
    rid, p = ready(app, rw, phone)
    homes = schedule_api(app, rid)["homes"]
    rows = p.page.locator("[data-schedule-home]")
    assert rows.count() == len(homes)
    for i, home in enumerate(homes):
        sub = " ".join(rows.nth(i).locator("small").first.inner_text().split())
        assert sub == f"{home['district']} · {home['broker_name']}", sub


def test_home_without_district_shows_only_the_agent(app, rw, phone):
    def no_district(body):
        for h in body["homes"]:
            h["district"] = None
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone(hook=rewrite_hook(no_district))
    p.go("/v3/schedule/" + rid, '[data-schedule3][data-schedule-state="ready"]')
    homes = schedule_api(app, rid)["homes"]
    sub = " ".join(p.page.locator("[data-schedule-home]").first.locator("small").first.inner_text().split())
    assert sub == homes[0]["broker_name"], sub
