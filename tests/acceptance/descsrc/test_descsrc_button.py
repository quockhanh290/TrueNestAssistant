"""DESCSRC "Lấy từ tin gốc" button (spec L5), bot and web.  Khanh 08/11 Q3: the button only makes a DRAFT the
broker can look at; tapping "Dùng" puts it in the box; the broker then saves.  On the bot there is no form, so
"Dùng" is the save (spec D3 default).  Callbacks keep postdesc:/postdescok: (bot.py routing unchanged).

Labels are not pinned; callback data, data- attributes and the database are."""
import pytest

from descsrc_harness import (BROKER, GOOD, OTHER, TYPED, app, bot_press, bot_prompt, buttons, confirmed,  # noqa: F401
                             descsrc, get, legacy, source_of, world)


def _cb(markup):
    return [data for _, data in buttons(markup)]


def _is_line_call(body):
    """SEC8 (Khanh 12/11): the line keeper (line_ai) request sends {"lines": [...]}; every other call is desc_ai."""
    msgs = body.get("messages") or [{}]
    return str(msgs[0].get("content", "")).startswith('{"lines":')


def _desc_calls(world):
    return [c for c in world.ai.calls if not _is_line_call(c)]


def _line_calls(world):
    return [c for c in world.ai.calls if _is_line_call(c)]


# --- bot -------------------------------------------------------------------------------------------------------
def test_bot_button_is_still_offered_on_the_description_prompt(world):
    lid = world.listing(description="")
    assert f"postdesc:{lid}" in _cb(bot_prompt(lid).reply_markup)


def test_bot_tap_shows_a_draft_and_saves_nothing(world):
    lid = world.listing(description="")
    q = bot_press(f"postdesc:{lid}")
    assert GOOD[0] in (q.text or ""), q.text
    assert f"postdescok:{lid}" in _cb(q.reply_markup), "the draft comes with a 'Dùng' button"
    assert len(_cb(q.reply_markup)) >= 2, "and a way out"
    assert world.desc(lid) == ""
    assert source_of(world, lid) in (None, "")


def test_bot_tap_on_existing_text_keeps_it_until_use(world):
    lid = confirmed(world)
    bot_press(f"postdesc:{lid}")
    assert world.desc(lid) == TYPED


def test_bot_use_saves_the_previewed_text_without_a_second_ai_call(world):
    lid = world.listing(description="")
    preview = bot_press(f"postdesc:{lid}")
    # SEC8 (Khanh 12/11): the preview is one desc_ai call + one line_ai call (2 counted calls); Dùng adds none
    assert len(_desc_calls(world)) == 1 and len(_line_calls(world)) == 1
    bot_press(f"postdescok:{lid}")
    assert GOOD[0] in world.desc(lid) and GOOD[0] in (preview.text or "")
    assert len(_desc_calls(world)) == 1, "Dùng must save the draft the broker saw, not ask the AI again"
    assert len(world.ai.calls) == 2, "Dùng must not call the line keeper either"
    assert source_of(world, lid) == "broker"
    assert GOOD[0] in descsrc().public_description(get(world, lid))


def test_bot_use_without_a_draft_writes_nothing(world):
    lid = world.listing(description="")
    bot_press(f"postdescok:{lid}")
    assert world.desc(lid) == "" and world.ai.calls == []


def test_bot_other_broker_cannot_preview_or_use(world):
    lid = world.listing(description="")
    bot_press(f"postdesc:{lid}")
    # SEC8 (Khanh 12/11): the owner's preview is desc_ai + line_ai; another broker's taps add NO call of any kind
    assert len(_desc_calls(world)) == 1 and len(_line_calls(world)) == 1
    owner_calls = len(world.ai.calls)
    bot_press(f"postdescok:{lid}", uid=OTHER)
    bot_press(f"postdesc:{lid}", uid=OTHER)
    assert world.desc(lid) == ""
    assert len(world.ai.calls) == owner_calls, "another broker must not spend AI (desc_ai or line_ai) on this listing"


def test_bot_flag_off_hides_the_button(world, monkeypatch):
    monkeypatch.setenv("DESC_AI", "0")
    try:
        from db import settings
        settings._invalidate(world.path)
    except Exception:
        pass
    lid = world.listing(description="")
    assert f"postdesc:{lid}" not in _cb(bot_prompt(lid).reply_markup)


def test_bot_prompt_says_customers_do_not_see_an_unconfirmed_text(world):
    """Spec D2 idea on the bot edit screen: the broker is told the text is not shown to customers yet."""
    lid = legacy(world)
    text = (bot_prompt(lid).text or "").lower()
    assert "khách" in text and "chưa" in text, text
    text2 = (bot_prompt(confirmed(world)).text or "").lower()
    assert "khách chưa" not in text2, text2


# --- web API ---------------------------------------------------------------------------------------------------
def test_web_preview_saves_nothing(app):
    lid = app.listing(description="")
    status, data = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    assert status == 200 and GOOD[0] in data.get("description", ""), (status, data)
    assert app.desc(lid) == "" and source_of(app, lid) in (None, "")


def test_web_save_after_use_confirms(app):
    """The form's Lưu sends PUT /api/listing/<id> {"fields": {"description": ...}}."""
    lid = app.listing(description="")
    _, data = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    status, res = app.call("PUT", f"/api/listing/{lid}", body={"fields": {"description": data["description"]}})
    assert status == 200, (status, res)
    assert source_of(app, lid) == "broker"
    assert GOOD[0] in descsrc().public_description(get(app, lid))


def test_bot_and_web_drafts_are_the_same_text(app):
    """Bot = web: one shared function makes the draft."""
    lid = app.listing(description="")
    _, web = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    q = bot_press(f"postdesc:{lid}")
    assert web.get("description") and web["description"] in (q.text or ""), (web, q.text)
