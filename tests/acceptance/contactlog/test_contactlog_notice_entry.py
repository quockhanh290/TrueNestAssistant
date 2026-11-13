"""CONTACTLOG C4 (the sentence above the send button, names from one server function), C5 (two doors), texts."""
import pathlib
import re
import types

import pytest

from contactlog_harness import (CONTACT, L, M, H, NAMES, ROOT, RENTER_TG, SCHED, T, TEXT_KEYS, app, booked, need,
                                phone, pick_homes, post_times, prod, rw, run, stage, start_hex)

LANGS = ("vi", "en", "ru", "zh", "ko")


# ---- C4 who will receive the number: server side ----------------------------------------------------------------------

def test_the_schedule_answer_names_the_brokers_who_will_get_the_number(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    status, body = app.call("GET", SCHED + rid, uid=RENTER_TG)
    assert status == 200
    assert body["share_with"] == sorted([NAMES[L], NAMES[T]])
    assert NAMES[M] not in str(body["share_with"]) and NAMES[H] not in str(body["share_with"])


def test_the_names_follow_the_shortlist(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    assert app.call("GET", SCHED + rid, uid=RENTER_TG)[1]["share_with"] == [NAMES[L]]
    pick_homes(app, rid, L, M)
    assert app.call("GET", SCHED + rid, uid=RENTER_TG)[1]["share_with"] == sorted([NAMES[L], NAMES[M]])


def test_the_names_come_from_one_shared_server_function(app, rw):
    """The page and any bot step read the same function (R24); the web answer must equal it."""
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    fn = need("renter.renter_schedule", "share_brokers")
    names = fn(rid)
    assert names == sorted([NAMES[L], NAMES[T]])
    assert app.call("GET", SCHED + rid, uid=RENTER_TG)[1]["share_with"] == names


def test_the_names_do_not_change_after_hours_are_sent(app, rw):
    s = stage(app, rw, uids=(L, T))
    assert app.call("GET", SCHED + s.rid, uid=RENTER_TG)[1]["share_with"] == sorted([NAMES[L], NAMES[T]])


def test_the_bot_has_no_send_hours_step_so_it_needs_no_sentence(app, rw):
    """Bot = web check: the bot only opens the web page (a web_app button), it never collects hours itself."""
    outbox = prod("renter.feat_renter_outbox")
    kinds = [name for name in dir(outbox) if "availab" in name.lower() or "send_hours" in name.lower()]
    assert kinds == [], f"the bot grew a send-hours step ({kinds}): it then needs the same sentence from share_brokers"


# ---- texts in five languages -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_the_new_texts_exist_in_every_language_with_their_placeholders(app, lang):
    status, body = app.call("GET", "/api/renter/schedule-texts/" + lang)
    assert status == 200
    texts = body["texts"]
    for key, placeholders in TEXT_KEYS.items():
        assert texts.get(key), f"{lang}: {key} is missing or empty"
        for token in placeholders:
            assert token in texts[key], f"{lang}: {key} lost {token}"


def test_the_vietnamese_note_says_only_the_one_who_confirms_sees_the_number(app):
    """Intent, not wording: the note carries {names}, {contact}, and says the number is for whoever fixes the hour."""
    text = app.call("GET", "/api/renter/schedule-texts/vi")[1]["texts"].get("schedule_share_note", "")
    assert "{names}" in text and "{contact}" in text
    assert re.search(r"chốt", text), "names the moment: when the broker fixes the hour"


# ---- C5 door one: the bot /my message -----------------------------------------------------------------------------------

class _Msg:
    def __init__(self):
        self.sent = []

    async def reply_text(self, body, reply_markup=None, **kw):
        self.sent.append((body, reply_markup))


def _my(tg=RENTER_TG):
    msg = _Msg()
    upd = types.SimpleNamespace(effective_chat=types.SimpleNamespace(type="private"),
                                effective_user=types.SimpleNamespace(id=tg, language_code="vi"), effective_message=msg)
    run(prod("renter.feat_renter").on_my(upd, types.SimpleNamespace(user_data={}, bot=None)))
    assert len(msg.sent) == 1
    return [b for row in msg.sent[0][1].inline_keyboard for b in row]


@pytest.mark.parametrize("handler", ["on_my", "on_start"])
def test_my_and_start_open_the_list_once_hours_were_sent(app, rw, handler):
    s = stage(app, rw)
    msg = _Msg()
    upd = types.SimpleNamespace(effective_chat=types.SimpleNamespace(type="private"),
                                effective_user=types.SimpleNamespace(id=RENTER_TG, language_code="vi"),
                                effective_message=msg)
    run(getattr(prod("renter.feat_renter"), handler)(upd, types.SimpleNamespace(user_data={}, bot=None)))
    buttons = [b for row in msg.sent[0][1].inline_keyboard for b in row]
    ours = [b for b in buttons if getattr(b, "web_app", None) and "/v2/contacts/" in b.web_app.url]
    assert len(ours) == 1 and s.rid in ours[0].web_app.url
    assert ours[0].text == prod("renter.renter_text").get("btn_contacts", "vi")


def test_my_has_no_list_button_before_hours_are_sent(app, rw):
    rw.scene()
    buttons = _my()
    assert [b for b in buttons if getattr(b, "web_app", None)], "control: /my has web buttons"
    assert [b for b in buttons if getattr(b, "web_app", None) and "/v2/contacts/" in b.web_app.url] == []


# ---- C5 door one and two: the mini app, startapp, page map ---------------------------------------------------------------

def test_the_startapp_code_opens_the_list(app, rw, phone):
    s = booked(app, rw)
    p = phone(start="ct_" + start_hex(s.rid))
    p.open_root()
    p.wait("[data-contacts-page]")
    assert p.page.url.endswith("/contacts/" + s.rid) or "/v2/contacts/" in p.page.url


def test_the_page_has_a_direct_url(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    p.go("/v2/contacts/" + s.rid, "[data-contacts-page]")
    p.wait('[data-contacts-state="ready"]')


def test_the_schedule_screen_links_to_the_list_only_after_hours_were_sent(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    p.schedule(rid)
    p.wait('[data-schedule-state="ready"]')
    assert p.count("[data-contacts-link]") == 0, "nothing to show before the first send"
    assert post_times(app, rid)[0] == 200
    p.schedule(rid)
    p.wait('[data-schedule-state="ready"]')
    p.wait("[data-contacts-link]")
    assert p.text("[data-contacts-link]").strip()


def test_one_tap_from_the_schedule_screen_reaches_the_list_and_back_returns(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    p.schedule(s.rid)
    p.wait("[data-contacts-link]")
    p.tap("[data-contacts-link]")
    p.wait("[data-contacts-page]")
    p.wait('[data-contacts-state="ready"]')
    assert p.page.evaluate("window.Telegram.WebApp.BackButton.visible") is True, "Telegram's BackButton, not a drawn one"


def test_the_page_map_lists_the_new_screen_and_its_startapp_code():
    source = pathlib.Path(ROOT, "docs", "design", "navigation-2026-10-17.md").read_text("utf-8")
    assert "/v2/contacts" in source and "ct_<12hex>" in source
