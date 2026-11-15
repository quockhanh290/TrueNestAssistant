"""RUIFIX8 items 3 and 4 (no world).
3: the pick screen title in Russian uses the right plural form, from one shared server function (like
   renter_text.notice_proposals_text); the screen draws the server's title, it does not fill {n} itself.
4: "under 50m walk to the beach" is a distance, not a budget; an English fee amount is not the budget.
   Both paths read the same budget: renter (renter_rules.read_request) and broker (client_rules).  Meaning only (G10).
"""
import datetime as dt
import re

import pytest

from rf8_harness import V2, need

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()
RU = {1: "объект", 2: "объекта", 3: "объекта", 4: "объекта", 5: "объектов", 11: "объектов", 21: "объект",
      22: "объекта", 25: "объектов"}


@pytest.mark.parametrize("n,form", sorted(RU.items()))
def test_3_pick_title_russian_plural(n, form):
    text = need("renter.renter_text", "pick_title_text")(n, "ru")
    words = re.findall(r"объект\w*", text)
    assert str(n) in text and words == [form], (n, text)


@pytest.mark.parametrize("lang", ["en", "vi", "zh", "ko"])
def test_3_guard_other_languages_keep_their_title(lang):
    from renter import renter_text
    assert need("renter.renter_text", "pick_title_text")(3, lang) == renter_text.get("pick_title", lang, n=3)


def test_3_pick_screen_draws_the_server_title():
    src = (V2 / "pages-schedule.js").read_text(encoding="utf-8")
    assert not re.search(r"t\(\s*'pick_title'\s*,\s*\{", src), "the pick screen still fills {n} itself (no plural)"


def renter(text):
    from renter import renter_rules
    return renter_rules.read_request(text, NOW)["parsed"].get("max_price")


def broker(text):
    from db import client_rules
    return client_rules.read_client_requirements(text).get("max_price")


PATHS = {"renter": renter, "broker": broker}

NOT_BUDGET = ["2 bedrooms Son Tra under 50m walk to the beach",
              "2 bedrooms, less than 200m to the beach",
              "2 bedrooms, service fee 500k",
              "2 bedrooms, management fee 1m",
              "2 bedrooms, fee: 2m"]
BUDGET = [("2 bedrooms under 15m, 50m walk to the beach", 15_000_000),
          ("2 bedrooms under 15m", 15_000_000),
          ("2 bedrooms, 12m per month, service fee included", 12_000_000),
          ("2 bedrooms, service fee 500k, 12m per month", 12_000_000),
          ("2 bedrooms, coffee shop nearby, 12m per month", 12_000_000)]


@pytest.mark.parametrize("text", NOT_BUDGET)
@pytest.mark.parametrize("path", sorted(PATHS))
def test_4_distance_or_fee_is_not_a_budget(path, text):
    got = PATHS[path](text)
    assert got is None, (path, text, got)


@pytest.mark.parametrize("text,rent", BUDGET)
@pytest.mark.parametrize("path", sorted(PATHS))
def test_4_guard_rent_stays(path, text, rent):
    got = PATHS[path](text)
    assert got == rent, (path, text, got)
