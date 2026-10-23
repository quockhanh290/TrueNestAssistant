"""REGEN acceptance: the broker setting "Bài đăng hiện gì" (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
Lane REGEN-A (template + setting), see _spec_regen.md "Lanes".

Owner 20/10 (memory project-regen-post-decisions-20-10, prompt section B):
one default per broker, location level district/ward/street/full (default
full) and four switches, all on by default; bot and mini app read and write
the same stored value (feedback-bot-web-parity).

Contract (_spec_regen.md section B):
  GET  /api/post-settings          -> 200 {"settings": {5 keys}}
  PUT  /api/post-settings {subset} -> 200 {"settings": {5 keys}} or
                                      400 {"error", "error_vi"} and no change
  bot  callback postset:open       -> the setting screen; the current level
       and every switch that is on carry "✅", a switch that is off carries
       "⬜"; a setting button carries the value it sets (R11: tapping the
       same old button twice never flips the value back).
"""
import pytest

from regen_harness import (DEFAULT_SETTINGS, LEVEL_LABELS, SWITCH_LABELS,
                           Harness, fold)

pytestmark = []


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _settings(h, uid):
    status, body = h.web_settings(uid)
    assert status == 200, (status, body)
    assert isinstance(body.get("settings"), dict), body
    return body["settings"]


def _bot_state(h, uid):
    """Read the five values from the bot setting buttons (markers, see the
    module docstring and regen_harness.bot_setting_screens)."""
    found = h.bot_setting_buttons(uid)

    def one(label):
        hits = [t for t, _d in found if fold(label) in fold(t)]
        assert len(hits) == 1, (label, [t for t, _d in found])
        return hits[0]
    level = [k for k, lab in LEVEL_LABELS.items() if one(lab).startswith("✅")]
    assert len(level) == 1, [t for t, _d in found]
    for k, lab in LEVEL_LABELS.items():
        assert one(lab).startswith(("✅", "⚪")), one(lab)
    switches = {}
    for key, lab in SWITCH_LABELS.items():
        text = one(lab)
        assert text.startswith(("✅", "⬜")), text
        switches[key] = text.startswith("✅")
    return dict(location_level=level[0], **switches)


def test_defaults_are_full_and_all_switches_on_on_both_surfaces(h):
    uid = h.broker(52001)
    assert _settings(h, uid) == DEFAULT_SETTINGS
    assert _bot_state(h, uid) == DEFAULT_SETTINGS


def test_partial_put_changes_only_the_named_keys(h):
    uid = h.broker(52002)
    body = h.set_ok(uid, show_costs=False)
    assert body["settings"] == dict(DEFAULT_SETTINGS, show_costs=False)
    h.set_ok(uid, location_level="ward")
    assert _settings(h, uid) == dict(DEFAULT_SETTINGS, show_costs=False, location_level="ward")


@pytest.mark.parametrize("bad", [
    {"location_level": "city"},
    {"location_level": ""},
    {"show_phone": "yes"},
    {"show_phone": 1},
    {"show_unit": True},
    {},
])
def test_bad_values_are_refused_with_a_vietnamese_reason_and_change_nothing(h, bad):
    uid = h.broker(52003)
    h.set_ok(uid, show_terms=False)
    before = _settings(h, uid)
    status, body = h.web("PUT", "/api/post-settings", bad, uid)
    assert status == 400, (bad, status, body)
    reason = body.get("error_vi") or ""
    assert reason and any(ch in reason for ch in "ăâđêôơưáàảãạéèóòúùíì"), body
    assert _settings(h, uid) == before


def test_put_body_that_is_not_an_object_is_400_not_500(h):
    uid = h.broker(52004)
    for raw in ([], "full", 3):
        status, body = h.web("PUT", "/api/post-settings", raw, uid)
        assert status == 400, (raw, status, body)
        assert body.get("error_vi"), body


def test_a_choice_made_in_the_bot_is_what_the_mini_app_reads(h):
    uid = h.broker(52010)
    h.bot_settings_tap(uid, LEVEL_LABELS["district"])
    h.bot_settings_tap(uid, SWITCH_LABELS["show_phone"])
    assert _settings(h, uid) == dict(DEFAULT_SETTINGS, location_level="district", show_phone=False)


def test_a_choice_made_in_the_mini_app_is_what_the_bot_shows(h):
    uid = h.broker(52011)
    h.set_ok(uid, location_level="street", show_deposit=False, show_terms=False)
    assert _bot_state(h, uid) == dict(DEFAULT_SETTINGS, location_level="street",
                                      show_deposit=False, show_terms=False)


def test_bot_setting_button_tapped_twice_or_from_an_old_message_does_not_flip_back(h):
    uid = h.broker(52012)
    data = [d for t, d in h.bot_setting_buttons(uid)
            if fold(SWITCH_LABELS["show_costs"]) in fold(t)][0]
    h.tap(uid, data)
    assert _settings(h, uid)["show_costs"] is False
    h.tap(uid, data)                        # same old button again
    assert _settings(h, uid)["show_costs"] is False
    h.restart()
    h.tap(uid, data)                        # old button after a restart
    assert _settings(h, uid)["show_costs"] is False
    assert _bot_state(h, uid)["show_costs"] is False


def test_bot_screen_after_restart_reads_the_stored_value(h):
    uid = h.broker(52013)
    h.bot_settings_tap(uid, LEVEL_LABELS["ward"])
    h.restart()
    assert _bot_state(h, uid)["location_level"] == "ward"


def test_settings_belong_to_one_broker_only(h):
    a, b = h.broker(52020), h.broker(52021)
    h.set_ok(a, location_level="district", show_phone=False)
    h.bot_settings_tap(a, SWITCH_LABELS["show_costs"])
    assert _settings(h, b) == DEFAULT_SETTINGS
    assert _bot_state(h, b) == DEFAULT_SETTINGS
    # a tap on broker A's old button by broker B changes only B's setting
    data = [d for t, d in h.bot_setting_buttons(a)
            if fold(SWITCH_LABELS["show_terms"]) in fold(t)][0]
    h.tap(a, data, as_user=b)
    assert _settings(h, a)["show_terms"] is True
    assert _settings(h, b)["show_terms"] is False


def test_bot_post_view_offers_the_setting(h):
    """The bot equivalent of Cài đặt › Bài đăng hiện gì is one tap from the
    post view (writeview, feat_write.py:401)."""
    uid = h.broker(52030)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    view = h.bot_view(uid, lid, "vi")
    targets = [d for _t, d, _w in h.buttons(view) if d and d.startswith("postset:")]
    assert targets == ["postset:open"], [t for t, _d, _w in h.buttons(view)]
    texts = [t for t, _d in h.bot_setting_buttons(uid)]
    for lab in list(LEVEL_LABELS.values()) + list(SWITCH_LABELS.values()):
        assert any(fold(lab) in fold(t) for t in texts), (lab, texts)
    assert len(texts) == 8, texts


def test_bot_setting_is_two_screens_switches_first_levels_second(h):
    """Owner 23/10 (Q3): entry is the button on the post screen; screen one
    has the four switches and one navigation button for the address level,
    screen two has the four levels; each message keeps at most 6 buttons."""
    uid = h.broker(52040)
    screens = h.bot_setting_screens(uid)
    assert len(screens) == 2, [[t for t, _d, _w in h.buttons(s)] for s in screens]
    first, second = screens

    def marked(screen):
        return [t for t, d, _w in h.buttons(screen) if d and t.startswith(("✅", "⬜", "⚪"))]
    for lab in SWITCH_LABELS.values():
        assert any(fold(lab) in fold(t) for t in marked(first)), (lab, marked(first))
    assert len(marked(first)) == 4, marked(first)
    nav = [d for t, d, _w in h.buttons(first)
           if d and d.startswith("postset:") and d != "postset:open" and not t.startswith(("✅", "⬜", "⚪"))]
    assert len(nav) == 1, [t for t, _d, _w in h.buttons(first)]
    nav_text = [t for t, d, _w in h.buttons(first) if d == nav[0]][0]
    assert fold(LEVEL_LABELS["full"]) in fold(nav_text), nav_text   # shows the current level
    for lab in LEVEL_LABELS.values():
        assert any(fold(lab) in fold(t) for t in marked(second)), (lab, marked(second))
    assert len(marked(second)) == 4, marked(second)
    for screen in screens:
        assert len(h.buttons(screen)) <= 6
