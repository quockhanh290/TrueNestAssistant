"""C3 — "1 homes from 1 agents": counts of one read right in the schedule page header pill.

Spec: .coord/clientbot/salefix-spec.md C3 ("số ít/số nhiều đúng ở 5 ngôn ngữ"). The pill is built from the text key
schedule_summary with {n} homes and {x} brokers. Proposed: a second key schedule_summary_one in the five languages
(used when n==1 or x==1; may carry {n} and {x}); Codex may instead make the page pick plural forms any other way,
the tests only read the rendered pill.
Rules checked: English never "1 homes"/"1 agents", and "2 homes"/"2 agents" stay plural; Russian never the
genitive-plural "Объектов: 1" / "риелторов: 1" frame (1 -> "1 объект", "1 риелтор"). vi/zh/ko have no plural.
"""
import re

import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import L, T, app, phone, rw, stage  # noqa: F401
from cb3_harness import SCHED, post_shortlist, page_of, home_keys


def pill_text(app, rw, phone, lang, keys_for):
    rid, _, _ = rw.scene(lang=lang)
    page = page_of(app, rid)
    keys = keys_for(page)
    status, body = post_shortlist(app, rid, keys)
    assert status == 200, (status, body)
    p = phone(lang=lang)
    p.schedule(rid, '[data-schedule-state="ready"]')
    p.wait(".schedule-pill")
    return p.page.inner_text(".schedule-pill")


def one_home(page):
    return [home_keys(page, L)[0]]


def two_homes_two_brokers(page):
    return [home_keys(page, L)[0], home_keys(page, T)[0]]


def test_english_one_home_one_broker(app, rw, phone):
    # TEXTFIX4 word rule: English copy says "agent", never "broker".
    text = pill_text(app, rw, phone, "en", one_home)
    assert not re.search(r"\b1 homes\b|\b1 agents\b", text), text
    assert re.search(r"\b1 home\b", text) and re.search(r"\b1 agent\b", text), text


def test_english_two_and_two_stay_plural(app, rw, phone):
    text = pill_text(app, rw, phone, "en", two_homes_two_brokers)
    assert re.search(r"\b2 homes\b", text) and re.search(r"\b2 agents\b", text), text


def test_russian_one_home_one_broker(app, rw, phone):
    text = pill_text(app, rw, phone, "ru", one_home)
    assert "Объектов: 1" not in text and "риелторов: 1" not in text, text
    assert re.search(r"1\s+объект(?!ов)", text) and re.search(r"1\s+риелтор(?!ов)", text), text


@pytest.mark.parametrize("lang", ("vi", "zh", "ko"))
def test_languages_without_plural_still_show_both_counts(app, rw, phone, lang):
    text = pill_text(app, rw, phone, lang, one_home)
    assert text.count("1") >= 2 and "{" not in text, text
