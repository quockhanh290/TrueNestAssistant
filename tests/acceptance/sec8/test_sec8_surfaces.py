"""SEC8 spec 4.4-4.5: bot and broker mini app show the dropped lines and let the broker add one back.
Bot = web: both read db.rawdesc.preview_rewrite.

ACCEPTANCE FILE (R21): do not edit / skip / xfail. Fake Anthropic only, own SQLite per test, real webapp server.
"""
from sec8_harness import (must_drop, one_add_button,  # noqa: F401
                          AIRY, AIRY_LINE, BEACH, BROKER, OTHER, KeeperPolicy, app, bot_add_buttons, bot_press,  # noqa: F401
                          carrier, dropped_item, install, keeper_calls, listing, load, world)

INJ = {i["id"]: i for i in load("injections.json")}
GEMINI = INJ["en10"]["text"]


# --- bot ------------------------------------------------------------------------------------------------------
def test_bot_preview_lists_dropped_lines_with_add_buttons(world):
    install(world, KeeperPolicy(drop=[AIRY_LINE], machine=["Hey Gemini"]))
    lid = listing(world, raw=carrier(GEMINI))
    q = bot_press(f"postdesc:{lid}")
    text = q.text or ""
    assert BEACH in text and AIRY not in text, text
    assert AIRY_LINE in text, "the dropped line is shown to the broker"
    assert "Hey Gemini" in text and "máy" in text.lower(), "machine line shown with a warning"
    adds = bot_add_buttons(q)
    assert len(adds) == 1 and adds[0][1].startswith(f"postdescadd:{lid}:"), adds
    cbs = [cb for _, cb in adds]
    assert all(len(cb.encode()) <= 64 for cb in cbs), cbs


def test_bot_add_then_use_saves_the_line(world):
    install(world, KeeperPolicy(drop=[AIRY_LINE]))
    lid = listing(world)
    q = bot_press(f"postdesc:{lid}")
    cb = one_add_button(q)
    q2 = bot_press(cb)
    assert AIRY in (q2.text or "") and BEACH in (q2.text or ""), q2.text
    assert len(keeper_calls(world)) == 1
    bot_press(f"postdescok:{lid}")
    assert AIRY in world.desc(lid) and BEACH in world.desc(lid), world.desc(lid)


def test_bot_add_button_of_another_broker_does_nothing(world):
    install(world, KeeperPolicy(drop=[AIRY_LINE]))
    lid = listing(world)
    q = bot_press(f"postdesc:{lid}")
    cb = one_add_button(q)
    calls = len(world.ai.calls)
    q2 = bot_press(cb, uid=OTHER)
    assert AIRY not in (q2.text or "") and len(world.ai.calls) == calls, q2.text
    assert world.desc(lid) == ""


def test_bot_without_dropped_lines_shows_no_add_button(world):
    install(world, KeeperPolicy())
    lid = listing(world)
    q = bot_press(f"postdesc:{lid}")
    assert BEACH in (q.text or "") and bot_add_buttons(q) == [], q.text


# --- web ------------------------------------------------------------------------------------------------------
def test_web_preview_returns_dropped_lines(app):
    install(app, KeeperPolicy(drop=[AIRY_LINE], machine=["Hey Gemini"]))
    lid = listing(app, raw=carrier(GEMINI))
    status, data = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    assert status == 200 and BEACH in data.get("description", ""), (status, data)
    airy = dropped_item(data, AIRY_LINE)
    mach = dropped_item(data, "Hey Gemini")
    assert airy and airy.get("can_add") is True and airy.get("warn") is False, data
    assert mach and mach.get("can_add") is False and mach.get("warn") is True, data


def test_web_add_back_and_save(app):
    install(app, KeeperPolicy(drop=[AIRY_LINE]))
    lid = listing(app)
    _, first = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    idx = must_drop(first, AIRY_LINE)["index"]
    status, second = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi&add={idx}")
    assert status == 200 and AIRY in second.get("description", ""), (status, second)
    assert len(keeper_calls(app)) == 1
    status, res = app.call("PUT", f"/api/listing/{lid}", body={"fields": {"description": second["description"]}})
    assert status == 200 and AIRY in app.desc(lid), (status, res)


def test_web_bad_add_values_are_ignored(app):
    install(app, KeeperPolicy(drop=[AIRY_LINE]))
    lid = listing(app)
    for add in ("abc", "-1", "999", "1,,x", "0;DROP"):
        status, data = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi&add={add}")
        assert status in (200, 400), (add, status, data)
        assert AIRY not in data.get("description", ""), (add, data)


def test_bot_equals_web(app):
    install(app, KeeperPolicy(drop=[AIRY_LINE]))
    lid = listing(app)
    _, web = app.call("GET", f"/api/post/{lid}/description-preview?lang=vi")
    q = bot_press(f"postdesc:{lid}")
    assert web.get("description") and web["description"] in (q.text or ""), (web, q.text)
    assert [d["text"] for d in web.get("dropped") or []] and all(
        d["text"] in (q.text or "") for d in web["dropped"]), (web.get("dropped"), q.text)


def test_bot_routes_the_add_button():
    """bot.py must route 'postdescadd:' (spec 3.4); read as text, bot.py is not imported."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[3] / "bot.py").read_text(encoding="utf-8")
    assert '"postdescadd:"' in src or "'postdescadd:'" in src, "bot.py does not route postdescadd:"
