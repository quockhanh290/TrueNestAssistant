"""VIEWDONEFIX: the mini app /v2/viewings (Playwright, like the VIEWDONE page tests). A viewing the renter answered is
drawn from the server's label, outside "Chưa ghi kết quả", without the fixed words "Chưa có kết quả" / "đã qua giờ hẹn"
and without "Khách không đến"; the broker's "Đã xem" action (data-vw="done", the feedback sheet) stays
(.coord/viewdonefix/spec.md, Tự áp 1)."""
from viewdonefix_harness import *  # noqa: F401,F403
from viewdonefix_harness import (AWAIT_SECTION, BROKER_TOKEN, DONE, HOUR, L, after, answer, app, booked,  # noqa: F401
                                 label_of, phone, rw)

SECTION_OF = """(id) => {
  const card = document.querySelector('[data-card="' + id + '"]');
  if (!card) return null;
  let el = card.closest('.tn-list');
  el = el ? el.previousElementSibling : null;
  while (el && !el.classList.contains('tn-sec')) el = el.previousElementSibling;
  return el ? el.textContent : '';
}"""


def _open(phone):
    p = phone(tg=L, token=BROKER_TOKEN)
    p.go("/v2/viewings", "[data-card]")
    return p


def _card(p, vid):
    cards = p.page.locator(f'[data-card="{vid}"]')
    assert cards.count() == 1, f"one card for {vid}: {cards.count()}"
    return cards.first


def test_answered_row_is_out_of_the_awaiting_group(app, rw, phone):
    s = booked(app, rw)
    answer(app, s, ["liked", "not_viewed"])
    p = _open(phone)
    _card(p, s.viewing_id)
    section = p.page.evaluate(SECTION_OF, str(s.viewing_id))
    assert section is not None and AWAIT_SECTION not in section, section


def test_answered_row_shows_the_server_label_not_fixed_words(app, rw, phone):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    p = _open(phone)
    card = _card(p, s.viewing_id)
    pills = [x.strip() for x in card.locator(".tn-pill").all_inner_texts()]
    assert pills == [DONE], f"one pill, the server label: {pills}"
    text = card.inner_text()
    assert "Chưa có kết quả" not in text, text
    assert "qua giờ hẹn" not in text.lower(), text
    assert "đã quá giờ" not in text.lower(), text


def test_answered_row_keeps_done_and_drops_no_show(app, rw, phone):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    p = _open(phone)
    card = _card(p, s.viewing_id)
    assert card.locator('[data-vw="noshow"]').count() == 0, "the renter said they went: no 'Khách không đến'"
    assert card.locator('[data-vw="resched"], [data-vw="cancel"]').count() == 0, "an answered viewing is not ahead"
    done = card.locator('[data-vw="done"]')
    assert done.count() == 1, "VIEWDONE 7.5: the broker can still record the viewing (feedback sheet)"
    done.click()
    p.page.wait_for_selector("[data-liked]")


# ---- control: an unanswered past viewing is unchanged ---------------------------------------------------------------------

def test_control_unanswered_past_row_stays_awaiting(app, rw, phone):
    s = booked(app, rw)
    after(s, HOUR + 60)
    p = _open(phone)
    card = _card(p, s.viewing_id)
    section = p.page.evaluate(SECTION_OF, str(s.viewing_id))
    assert section is not None and AWAIT_SECTION in section, section
    assert card.locator('[data-vw="done"]').count() == 1
    assert card.locator('[data-vw="noshow"]').count() == 1
    assert DONE not in [x.strip() for x in card.locator(".tn-pill").all_inner_texts()]
